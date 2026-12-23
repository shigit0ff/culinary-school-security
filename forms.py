from flask_wtf import FlaskForm
from wtforms import (BooleanField, DateTimeLocalField, DecimalField,
                     IntegerField, PasswordField, SelectField, StringField,
                     TextAreaField)
from wtforms.validators import (DataRequired, Email, EqualTo, Length,
                                NumberRange, Optional, Regexp)


class LoginForm(FlaskForm):
    username = StringField("Логин", validators=[DataRequired(), Length(3, 64)])
    password = PasswordField("Пароль", validators=[DataRequired()])


class RegisterForm(FlaskForm):
    username = StringField("Логин", validators=[DataRequired(), Length(3, 64)])
    email = StringField("Email", validators=[DataRequired(), Email()])
    full_name = StringField("ФИО", validators=[DataRequired(), Length(2, 255)])
    phone = StringField("Телефон", validators=[
        Optional(),
        Regexp(r"^\+?[0-9\s\-\(\)]{7,20}$",
               message="Телефон: 7–20 символов (цифры, +, -, пробелы, скобки)")
    ])
    password = PasswordField("Пароль", validators=[DataRequired(), Length(8, 128)])
    password2 = PasswordField("Повтор пароля", validators=[DataRequired(), EqualTo("password")])


class RecipeForm(FlaskForm):
    title = StringField("Название", validators=[DataRequired(), Length(2, 200)])
    description = TextAreaField("Описание", validators=[Optional()])
    ingredients = TextAreaField("Ингредиенты", validators=[Optional()])
    cook_time_min = IntegerField("Время (мин)", validators=[Optional(), NumberRange(1, 1000)])


class BookingForm(FlaskForm):
    station_id = SelectField("Рабочее место", coerce=int, validators=[DataRequired()])
    booking_date = DateTimeLocalField("Дата и время", format="%Y-%m-%dT%H:%M", validators=[DataRequired()])


class PromoActivateForm(FlaskForm):
    code = StringField("Код", validators=[DataRequired(), Length(4, 32)])


class GiftActivateForm(FlaskForm):
    code = StringField("Код подарочного сертификата", validators=[DataRequired(), Length(4, 32)])


class ChangePasswordForm(FlaskForm):
    """Смена пароля самим пользователем (личный кабинет)."""
    old_password = PasswordField("Текущий пароль", validators=[DataRequired()])
    new_password = PasswordField("Новый пароль", validators=[DataRequired(), Length(8, 128)])
    new_password2 = PasswordField("Повтор нового пароля",
                                  validators=[DataRequired(), EqualTo("new_password")])


class AdminUserForm(FlaskForm):
    """Редактирование пользователя администратором."""
    role = SelectField("Роль", choices=[("client", "Клиент"), ("employee", "Сотрудник"),
                                        ("admin", "Администратор")],
                       validators=[DataRequired()])
    is_active = BooleanField("Активен", default=True)


class AdminResetPasswordForm(FlaskForm):
    """Сброс пароля пользователю администратором."""
    new_password = PasswordField("Новый пароль", validators=[DataRequired(), Length(8, 128)])
