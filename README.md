# Защищённая ИС «Кулинарная школа»

Курсовая работа по дисциплине **ТиМП**  
Студент: Волобуев Е.И., группа ИБ-51б

## Этапы 2–4

- Инициализация проекта (venv, Flask, psycopg2, .env)
- CRUD через ORM Flask-SQLAlchemy (защита от SQL-инъекций)
- ≥ 5000 записей (seed.py) + готовность к DataLens
- Аутентификация (Bcrypt/pbkdf2 + salt), роли, декораторы
- Шифрование телефона (Fernet / cryptography)
- Secure cookies (HttpOnly, Secure, SameSite) + CSRF (Flask-WTF)
- Журнал аудита
- Функциональное и security-тестирование

## Быстрый старт

```bash
# 1. Виртуальное окружение
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# 2. Зависимости
pip install -r requirements.txt

# 3. PostgreSQL — создайте БД и пользователя
# CREATE USER culinary_user WITH PASSWORD 'strong_password';
# CREATE DATABASE culinary_school OWNER culinary_user;

# 4. Конфиг
cp .env.example .env
# Отредактируйте .env:
#   SECRET_KEY=...
#   DATABASE_URL=postgresql+psycopg2://culinary_user:strong_password@localhost:5432/culinary_school
#   FERNET_KEY=$(python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")

# 5. Таблицы + тестовые данные (≥ 5000 рецептов)
python seed.py

# 6. Запуск
python app.py
# → http://127.0.0.1:5000
```

### Тестовые учётки

| Логин  | Пароль     | Роль      |
|--------|------------|-----------|
| admin  | Admin123!  | admin     |
| chef   | Chef123!   | employee  |
| client | Client123! | client    |

## Структура

```
culinary_school/
├── app.py              # точка входа
├── config.py           # конфиг + secure cookies
├── models.py           # SQLAlchemy модели
├── security.py         # Fernet, role_required, audit
├── forms.py            # WTForms + CSRF
├── seed.py             # ≥ 5000 записей
├── routes/             # blueprints
├── templates/
├── static/
└── .env.example
```

## Проверка защиты (этап 4)

1. **SQL-инъекция** — в поиск/формы ввести `' OR 1=1 --` → ORM параметризует, данные не утекают.
2. **XSS** — в название рецепта `<script>alert(1)</script>` → Jinja2 экранирует.
3. **Обход авторизации** — открыть `/admin` без входа → редирект на login; под client → 403 + запись в audit_logs.
4. **Повтор промокода** — активировать код дважды → вторая попытка отклонена.
5. **CSRF** — POST без токена → 400.
6. **Скриншоты** — сохранить: 403-страницу, запись в журнале аудита, отказ повторной активации.

## Yandex DataLens

1. Подключите PostgreSQL как источник.
2. Датасет: `recipes`, `bookings`, `promo_codes`.
3. Чарт: бронирования по дням, топ рецептов, использования промокодов.

## Репозиторий

https://github.com/shigit0ff/culinary-school-security
