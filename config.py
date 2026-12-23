import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

basedir = os.path.abspath(os.path.dirname(__file__))


def _default_database_uri() -> str:
    """SQLite по умолчанию — не требует установки PostgreSQL.

    Для PostgreSQL создайте .env с строкой:
    DATABASE_URL=postgresql+psycopg2://culinary_user:password@localhost:5432/culinary_school
    (плюс: pip install psycopg2-binary и установленный сервер PostgreSQL)
    """
    return "sqlite:///" + os.path.join(basedir, "culinary_school.db")


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-insecure-key-change-me")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL") or _default_database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "connect_args": {
            "client_encoding": "utf8"
        }
    }

    # ---------- Настройка cookies (защита от XSS/CSRF на стороне клиента) ----------
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "False").lower() == "true"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=2)
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE

    # ---------- CSRF-защита форм (Flask-WTF) ----------
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600

    # ---------- Ключи шифрования (только из .env, НЕ в коде!) ----------
    # FIELD_ENCRYPTION_KEY — для симметричного шифрования персональных полей (телефон) в models.py
    FIELD_ENCRYPTION_KEY = os.environ.get("FIELD_ENCRYPTION_KEY")


class TestConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_ENGINE_OPTIONS = {}