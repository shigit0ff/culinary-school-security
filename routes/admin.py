from flask import Blueprint, render_template, abort
from flask_login import login_required, current_user

from models import User, AuditLog, PromoCode, GiftCertificate, Recipe, Booking
from security import role_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
@login_required
@role_required("admin")
def dashboard():
    stats = {
        "users": User.query.count(),
        "recipes": Recipe.query.count(),
        "bookings": Booking.query.count(),
        "promos": PromoCode.query.count(),
        "gifts": GiftCertificate.query.count(),
        "logs": AuditLog.query.count(),
    }
    recent_logs = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(30).all()
    return render_template("admin/dashboard.html", stats=stats, logs=recent_logs)


@admin_bp.route("/users")
@login_required
@role_required("admin")
def users():
    users_list = User.query.order_by(User.created_at.desc()).all()
    return render_template("admin/users.html", users=users_list)


@admin_bp.route("/logs")
@login_required
@role_required("admin")
def logs():
    logs_list = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(200).all()
    return render_template("admin/logs.html", logs=logs_list)
