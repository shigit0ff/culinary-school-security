from flask import Blueprint, render_template, abort, request, redirect, url_for, flash
from flask_login import login_required, current_user

from models import db, User, AuditLog, PromoCode, GiftCertificate, Recipe, Booking
from security import role_required, log_action
from forms import AdminUserForm, AdminResetPasswordForm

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


@admin_bp.route("/users/<int:user_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("admin")
def edit_user(user_id):
    user = User.query.get_or_404(user_id)
    form = AdminUserForm(obj=user)
    if form.validate_on_submit():
        user.role = form.role.data
        user.is_active = form.is_active.data
        db.session.commit()
        log_action("user_update", "user", user.id,
                   {"role": user.role, "is_active": user.is_active})
        flash("Данные пользователя обновлены", "success")
        return redirect(url_for("admin.users"))
    return render_template("admin/user_edit.html", form=form, user=user)


@admin_bp.route("/users/<int:user_id>/reset-password", methods=["POST"])
@login_required
@role_required("admin")
def reset_password(user_id):
    user = User.query.get_or_404(user_id)
    form = AdminResetPasswordForm()
    if form.validate_on_submit():
        user.set_password(form.new_password.data)
        db.session.commit()
        log_action("admin_reset_password", "user", user.id)
        flash("Пароль пользователя сброшен", "success")
    else:
        flash("Ошибка: пароль должен быть от 8 символов", "danger")
    return redirect(url_for("admin.edit_user", user_id=user.id))