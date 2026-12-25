"""Средства защиты: шифрование Fernet, аудит, декораторы ролей, хеширование IP."""
import os
import hashlib
from functools import wraps
from flask import abort, request
from flask_login import current_user
from cryptography.fernet import Fernet, InvalidToken

from models import db, AuditLog


def get_fernet() -> Fernet:
    key = os.environ.get("FERNET_KEY")
    if not key:
        # Только для dev: генерируем временный ключ (в prod обязательно из .env)
        key = Fernet.generate_key().decode()
        os.environ["FERNET_KEY"] = key
    return Fernet(key.encode() if isinstance(key, str) else key)


def encrypt_phone(phone: str) -> bytes:
    if not phone:
        return b""
    return get_fernet().encrypt(phone.encode("utf-8"))


def decrypt_phone(token: bytes) -> str:
    if not token:
        return ""
    try:
        return get_fernet().decrypt(token).decode("utf-8")
    except InvalidToken:
        return "[ошибка расшифровки]"


def _hash_ip(ip: str | None) -> str | None:
    """
    Хеширование IP-адреса (SHA-256).
    В журнал аудита сохраняется только хеш, а не реальный IP.
    Это повышает защиту персональных данных.
    """
    if not ip:
        return None
    # Берём первые 32 символа хеша (достаточно для уникальности в рамках системы)
    return hashlib.sha256(ip.encode("utf-8")).hexdigest()[:32]


def role_required(*roles):
    """Декоратор ограничения доступа по ролям."""
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)
            if current_user.role not in roles:
                log_action(
                    "access_denied",
                    details={"path": request.path, "role": current_user.role}
                )
                abort(403)
            return f(*args, **kwargs)
        return wrapped
    return decorator


def log_action(action: str, object_type: str = None, object_id: int = None, details: dict = None):
    """Запись в журнал аудита. IP-адрес сохраняется в виде хеша."""
    try:
        raw_ip = request.remote_addr if request else None

        entry = AuditLog(
            user_id=current_user.id if current_user.is_authenticated else None,
            action=action,
            object_type=object_type,
            object_id=object_id,
            ip_address=_hash_ip(raw_ip),   # ← теперь сохраняется хеш, а не открытый IP
            details=details or {},
        )
        db.session.add(entry)
        db.session.commit()
    except Exception:
        db.session.rollback()