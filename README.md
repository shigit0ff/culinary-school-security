Markdown
# Защищённая ИС «Кулинарная школа»

Курсовая работа по дисциплине **ТиМП**  
Студент: Волобуев Е.И., группа ИБ-51б

## Этапы 1–4

- Инициализация проекта (venv, Flask, SQLAlchemy, .env)
- CRUD через ORM Flask-SQLAlchemy (защита от SQL-инъекций)
- ≥ 5000 записей (seed.py) + готовность к DataLens
- Аутентификация (PBKDF2-SHA256 + соль), роли, декораторы
- Шифрование телефона (Fernet / cryptography)
- Secure cookies (HttpOnly, Secure, SameSite) + CSRF (Flask-WTF)
- Журнал аудита
- Функциональное и security-тестирование

## Быстрый старт

```bash
# 1. Виртуальное окружение
python -m venv venv
venv\Scripts\activate          # Windows

# 2. Зависимости
pip install -r requirements.txt

# 3. Конфиг
copy .env.example .env
# Отредактируйте .env:
#   SECRET_KEY=сгенерируйте_случайную_строку
#   FERNET_KEY=$(python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")

# 4. Таблицы + тестовые данные
python seed.py

# 5. Запуск
python app.py
# → http://127.0.0.1:5000
По умолчанию используется SQLite (culinary_school.db).
Для production можно переключиться на PostgreSQL через переменную DATABASE_URL в .env.

### Тестовые учётки

| Логин  | Пароль     | Роль      |
|--------|------------|-----------|
| admin  | Admin123!  | admin     |
| chef   | Chef123!   | employee  |
| client | Client123! | client    |

## Структура
Текст
culinary-school-security/
├── app.py              # точка входа
├── config.py           # конфиг + secure cookies (SQLite по умолчанию)
├── models.py           # модели БД
├── forms.py            # WTForms
├── security.py         # PBKDF2, Fernet, роли, аудит
├── seed.py             # генерация ≥ 5000 рецептов
├── export_csv.py       # экспорт в CSV для DataLens
├── routes/             # blueprints
├── templates/          # HTML-шаблоны
├── static/             # CSS
├── images/             # скриншоты интерфейса и тестов
├── TESTING.md          # чек-лист тестирования
├── .env.example
└── requirements.txt
## Yandex DataLens
Bash
python export_csv.py
Создаётся папка csv_export/ с файлами:

recipes.csv
bookings.csv
promos.csv
Их нужно загрузить в [Yandex DataLens](https://datalens.yandex.cloud/) через «Загрузка файлов».

## Проверка защиты (этап 4)
SQL-инъекция — в поиск/формы ввести ' OR 1=1 -- → ORM параметризует, данные не утекают.
XSS — в название рецепта <script>alert(1)</script> → Jinja2 экранирует.
Обход авторизации — открыть /admin без входа → редирект на login; под client → 403 + запись в audit_logs.
Повтор промокода — активировать код дважды → вторая попытка отклонена.
CSRF — POST без токена → 400.
Скриншоты — сохранить: 403-страницу, запись в журнале аудита, отказ повторной активации.
## Репозиторий
[github.com/shigit0ff/culinary-school-security](https://github.com/shigit0ff/culinary-school-security)