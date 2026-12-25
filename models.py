from datetime import datetime

from flask import current_app
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from cryptography.fernet import Fernet
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

db = SQLAlchemy()

# Argon2 — алгоритм хеширования паролей.
_password_hasher = PasswordHasher()


def _get_fernet() -> Fernet:
    """Получение ключа шифрования из конфигурации."""
    return Fernet(
        current_app.config["FIELD_ENCRYPTION_KEY"].encode()
    )


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    phone_encrypted = db.Column(db.LargeBinary)
    full_name = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="client")
    # --- НОВОЕ: баланс и персональная скидка ---
    balance = db.Column(db.Numeric(10, 2), default=0)
    discount_percent = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    recipes = db.relationship("Recipe", backref="author", lazy="dynamic")
    bookings = db.relationship("Booking", backref="client", lazy="dynamic")
    certificates = db.relationship("Certificate", backref="buyer", lazy="dynamic")

    def set_password(self, password: str) -> None:
        self.password_hash = _password_hasher.hash(password)

    def check_password(self, password: str) -> bool:
        try:
            return _password_hasher.verify(self.password_hash, password)
        except VerifyMismatchError:
            return False
        except Exception:
            return False

    def set_phone(self, plain_phone: str) -> None:
        self.phone_encrypted = _get_fernet().encrypt(plain_phone.encode())

    def get_phone(self) -> str | None:
        if not self.phone_encrypted:
            return None
        return _get_fernet().decrypt(self.phone_encrypted).decode()

    def has_role(self, *roles) -> bool:
        return self.role in roles

    def __repr__(self):
        return f"<User {self.username} ({self.role})>"


class Recipe(db.Model):
    __tablename__ = "recipes"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False, index=True)
    description = db.Column(db.Text)
    ingredients = db.Column(db.Text)
    cook_time_min = db.Column(db.Integer)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    is_published = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Recipe {self.title}>"


# --- НОВОЕ: кулинарный курс ---
class Course(db.Model):
    __tablename__ = "courses"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(128), nullable=False)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    duration_min = db.Column(db.Integer, default=90)
    is_active = db.Column(db.Boolean, default=True)

    bookings = db.relationship("Booking", backref="course", lazy="dynamic")

    def __repr__(self):
        return f"<Course {self.title} ({self.price} ₽)>"


class Booking(db.Model):
    __tablename__ = "bookings"

    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    # вместо station_id теперь course_id + цена бронирования
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id"), nullable=False)
    booking_date = db.Column(db.DateTime, nullable=False, index=True)
    price = db.Column(db.Numeric(10, 2), default=0)
    # confirmed / paid / cancelled / completed
    status = db.Column(db.String(20), default="confirmed")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Booking {self.id} course={self.course_id}>"


class Certificate(db.Model):
    __tablename__ = "certificates"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(32), unique=True, nullable=False, index=True)
    buyer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    course_name = db.Column(db.String(200), nullable=False)
    is_activated = db.Column(db.Boolean, default=False)
    activation_date = db.Column(db.DateTime)
    price = db.Column(db.Numeric(10, 2), default=0)
    issued_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Certificate {self.code}>"


class PromoCode(db.Model):
    __tablename__ = "promo_codes"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(32), unique=True, nullable=False, index=True)
    discount_percent = db.Column(db.Integer, default=10)
    max_uses = db.Column(db.Integer, default=1)
    current_uses = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    valid_from = db.Column(db.DateTime, default=datetime.utcnow)
    valid_to = db.Column(db.DateTime)
    # --- НОВОЕ: кто выдал промокод ---
    issued_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def is_valid(self) -> bool:
        """Проверка действительности промокода."""
        now = datetime.utcnow()

        if not self.is_active:
            return False

        if self.current_uses >= self.max_uses:
            return False

        if self.valid_from and now < self.valid_from:
            return False

        if self.valid_to and now > self.valid_to:
            return False

        return True

    def __repr__(self):
        return f"<PromoCode {self.code}>"


class GiftCertificate(db.Model):
    __tablename__ = "gift_certificates"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(32), unique=True, nullable=False, index=True)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    is_activated = db.Column(db.Boolean, default=False)
    activated_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    activated_at = db.Column(db.DateTime)
    # --- НОВОЕ: кто выдал сертификат ---
    issued_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<GiftCertificate {self.code}>"


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.BigInteger, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    action = db.Column(db.String(64), nullable=False)
    object_type = db.Column(db.String(64))
    object_id = db.Column(db.Integer)
    ip_address = db.Column(db.String(45))
    details = db.Column(db.JSON)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    user = db.relationship("User", backref="audit_logs")

    def __repr__(self):
        return f"<AuditLog {self.action} by {self.user_id}>"


class PromoRedemption(db.Model):
    """История активации промокодов."""

    __tablename__ = "promo_redemptions"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    promo_id = db.Column(
        db.Integer,
        db.ForeignKey("promo_codes.id"),
        nullable=False
    )

    redeemed_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    __table_args__ = (
        db.UniqueConstraint(
            "user_id",
            "promo_id",
            name="uq_user_promo_redemption"
        ),
    )

    user = db.relationship("User", backref="promo_redemptions")
    promo = db.relationship("PromoCode", backref="redemptions")

    def __repr__(self):
        return (
            f"<PromoRedemption "
            f"user={self.user_id} promo={self.promo_id}>"
        )