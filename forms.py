from datetime import datetime

from flask_wtf import FlaskForm
from wtforms import (
    BooleanField, DateTimeLocalField, IntegerField, PasswordField,
    SelectField, StringField, TextAreaField
)
from wtforms.validators import (
    DataRequired, Email, EqualTo, Length, NumberRange,
    Optional, Regexp, ValidationError
)


# --- ИЗМЕНЕНО: не пропускает строки без букв ("---", "   "),
#     первая буква обязательна ---
ONLY_LETTERS = Regexp(
    r"^(?=.*[A-Za-zА-Яа-яЁё])[A-Za-zА-Яа-яЁё][A-Za-zА-Яа-яЁё\s\-]*$",
    message="Допускаются только буквы, пробел и дефис; "
            "должна быть хотя бы одна буква (например: Иванов Иван)."
)


class LoginForm(FlaskForm):
    username = StringField(
        "Логин",
        validators=[DataRequired(), Length(3, 64)]
    )
    password = PasswordField("Пароль", validators=[DataRequired()])


class RegisterForm(FlaskForm):
    username = StringField(
        "Логин",
        validators=[DataRequired(), Length(3, 64), ONLY_LETTERS]
    )
    email = StringField("Email", validators=[DataRequired(), Email()])
    full_name = StringField(
        "ФИО",
        validators=[DataRequired(), Length(2, 255), ONLY_LETTERS]
    )
    # --- ИЗМЕНЕНО: подсказка с конкретными символами ---
    phone = StringField(
        "Телефон",
        validators=[
            Optional(),
            Regexp(
                r"^\+?[0-9][0-9\s\-\(\)]{6,19}$",
                message="Формат: +7 999 123-45-67. "
                        "Допускаются цифры, пробел, +, - и круглые скобки."
            )
        ]
    )
    password = PasswordField(
        "Пароль",
        validators=[DataRequired(), Length(8, 128)]
    )
    password2 = PasswordField(
        "Повтор пароля",
        validators=[DataRequired(), EqualTo("password")]
    )


class RecipeForm(FlaskForm):
    title = StringField(
        "Название",
        validators=[DataRequired(), Length(2, 200), ONLY_LETTERS]
    )
    description = TextAreaField("Описание", validators=[Optional()])
    ingredients = TextAreaField("Ингредиенты", validators=[Optional()])
    cook_time_min = IntegerField(
        "Время (мин)",
        validators=[Optional(), NumberRange(1, 1000)]
    )


# --- ИЗМЕНЕНО: бронирование курса вместо рабочего места ---
class BookingForm(FlaskForm):
    course_id = SelectField(
        "Кулинарный курс",
        coerce=int,
        validators=[DataRequired()]
    )
    booking_date = DateTimeLocalField(
        "Дата и время",
        format="%Y-%m-%dT%H:%M",
        validators=[DataRequired()]
    )
    pay_with_balance = BooleanField("Оплатить с баланса")

    def validate_booking_date(self, field):
        if field.data < datetime.now():
            raise ValidationError(
                "Нельзя бронировать на прошедшую дату и время!"
            )


# --- НОВОЕ: сотрудник бронирует курс за клиента ---
class EmployeeBookingForm(BookingForm):
    user_id = SelectField("Клиент", coerce=int, validators=[DataRequired()])


# --- НОВОЕ: выдача подарочного сертификата ---
class IssueGiftForm(FlaskForm):
    amount = IntegerField(
        "Номинал, ₽",
        validators=[DataRequired(), NumberRange(100, 100000,
                    message="Номинал от 100 до 100000 ₽")]
    )


# --- НОВОЕ: создание промокода ---
class IssuePromoForm(FlaskForm):
    code = StringField(
        "Код (пусто — сгенерировать автоматически)",
        validators=[Optional(), Length(4, 32)]
    )
    discount_percent = IntegerField(
        "Скидка, %",
        validators=[DataRequired(), NumberRange(1, 90,
                    message="Скидка от 1 до 90%")]
    )
    max_uses = IntegerField(
        "Максимум использований",
        validators=[DataRequired(), NumberRange(1, 10000)],
        default=1
    )


# --- НОВОЕ: управление курсами (админ) ---
class CourseForm(FlaskForm):
    title = StringField(
        "Название курса",
        validators=[DataRequired(), Length(2, 128)]
    )
    price = IntegerField(
        "Цена, ₽",
        validators=[DataRequired(), NumberRange(1, 1000000)]
    )
    duration_min = IntegerField(
        "Длительность, мин",
        validators=[Optional(), NumberRange(15, 1000)],
        default=90
    )
    is_active = BooleanField("Активен", default=True)


class PromoActivateForm(FlaskForm):
    code = StringField(
        "Код",
        validators=[DataRequired(), Length(4, 32)]
    )


class GiftActivateForm(FlaskForm):
    code = StringField(
        "Код подарочного сертификата",
        validators=[DataRequired(), Length(4, 32)]
    )


class ChangePasswordForm(FlaskForm):
    """Смена пароля пользователем."""

    old_password = PasswordField(
        "Текущий пароль",
        validators=[DataRequired()]
    )
    new_password = PasswordField(
        "Новый пароль",
        validators=[DataRequired(), Length(8, 128)]
    )
    new_password2 = PasswordField(
        "Повтор нового пароля",
        validators=[DataRequired(), EqualTo("new_password")]
    )


class AdminUserForm(FlaskForm):
    """Редактирование пользователя администратором."""

    role = SelectField(
        "Роль",
        choices=[
            ("client", "Клиент"),
            ("employee", "Сотрудник"),
            ("admin", "Администратор")
        ],
        validators=[DataRequired()]
    )
    is_active = BooleanField("Активен", default=True)


class AdminResetPasswordForm(FlaskForm):
    """Сброс пароля пользователю администратором."""

    new_password = PasswordField(
        "Новый пароль",
        validators=[DataRequired(), Length(8, 128)]
    )