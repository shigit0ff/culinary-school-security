from flask import Blueprint, render_template, abort, request, redirect, url_for, flash
from flask_login import login_required, current_user

from models import (
    db, User, AuditLog, PromoCode, GiftCertificate,
    Recipe, Booking, PromoRedemption, Certificate, Course
)
from security import role_required, log_action
from forms import AdminUserForm, AdminResetPasswordForm, CourseForm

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
        "courses": Course.query.count(),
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


# ---------- Смена роли прямо из таблицы пользователей ----------

@admin_bp.route("/users/<int:user_id>/role", methods=["POST"])
@login_required
@role_required("admin")
def change_role(user_id):
    user = User.query.get_or_404(user_id)

    # Нельзя менять роль самому себе — чтобы админ не лишил себя прав
    if user.id == current_user.id:
        flash("Нельзя изменить роль самому себе", "danger")
        return redirect(url_for("admin.users"))

    new_role = request.form.get("role")
    if new_role not in ("client", "employee", "admin"):
        flash("Неверная роль", "danger")
        return redirect(url_for("admin.users"))

    user.role = new_role
    db.session.commit()
    log_action("change_role", "user", user.id, {"new_role": new_role})
    flash(f"Роль пользователя {user.username} изменена на «{new_role}»", "success")
    return redirect(url_for("admin.users"))


# ---------- Удаление рецептов админом ----------

@admin_bp.route("/recipes/<int:recipe_id>/delete", methods=["POST"])
@login_required
@role_required("admin")
def delete_recipe(recipe_id):
    recipe = Recipe.query.get_or_404(recipe_id)
    title = recipe.title
    db.session.delete(recipe)
    db.session.commit()
    log_action("delete_recipe", "recipe", recipe_id, {"title": title})
    flash(f"Рецепт «{title}» удалён", "success")
    return redirect(url_for("recipes.catalog"))


# ==========================================
# УПРАВЛЕНИЕ ПРОМОКОДАМИ И СЕРТИФИКАТАМИ
# ==========================================

@admin_bp.route("/users/<int:user_id>/benefits")
@login_required
@role_required("admin")
def user_benefits(user_id):
    user = User.query.get_or_404(user_id)

    promo_redemptions = (
        PromoRedemption.query
        .filter_by(user_id=user.id)
        .all()
    )

    gift_certificates = (
        GiftCertificate.query
        .filter_by(activated_by=user.id, is_activated=True)
        .all()
    )

    certificates = Certificate.query.filter_by(
        buyer_id=user.id
    ).all()

    return render_template(
        "admin/user_benefits.html",
        user=user,
        promo_redemptions=promo_redemptions,
        gift_certificates=gift_certificates,
        certificates=certificates
    )


# Отмена промокода у конкретного пользователя

@admin_bp.route(
    "/users/<int:user_id>/promo/<int:redemption_id>/cancel",
    methods=["POST"]
)
@login_required
@role_required("admin")
def cancel_user_promo(user_id, redemption_id):
    user = User.query.get_or_404(user_id)

    redemption = PromoRedemption.query.filter_by(
        id=redemption_id,
        user_id=user.id
    ).first_or_404()

    promo = PromoCode.query.get(redemption.promo_id)

    promo_code = promo.code if promo else "Неизвестный"

    if promo:
        promo.current_uses = max(0, promo.current_uses - 1)

    # Сбрасываем скидку пользователю, если она была от этого промокода
    if user.discount_percent and promo and user.discount_percent == promo.discount_percent:
        user.discount_percent = 0

    db.session.delete(redemption)
    db.session.commit()

    log_action(
        "admin_cancel_user_promo",
        "promo_redemption",
        redemption_id,
        {
            "user_id": user.id,
            "username": user.username,
            "promo_code": promo_code
        }
    )

    flash(
        f"Промокод {promo_code} отменён для пользователя {user.username}.",
        "success"
    )

    return redirect(
        url_for("admin.user_benefits", user_id=user.id)
    )


# Отмена подарочного сертификата

@admin_bp.route(
    "/users/<int:user_id>/gift/<int:gift_id>/cancel",
    methods=["POST"]
)
@login_required
@role_required("admin")
def cancel_user_gift(user_id, gift_id):
    user = User.query.get_or_404(user_id)

    gift = GiftCertificate.query.filter_by(
        id=gift_id,
        activated_by=user.id
    ).first_or_404()

    gift_code = gift.code
    amount = float(gift.amount or 0)

    # Возвращаем деньги с баланса (если хватает)
    current_balance = float(user.balance or 0)
    if current_balance >= amount:
        user.balance = current_balance - amount
    else:
        user.balance = 0

    gift.is_activated = False
    gift.activated_by = None
    gift.activated_at = None

    db.session.commit()

    log_action(
        "admin_cancel_gift",
        "gift_certificate",
        gift.id,
        {
            "user_id": user.id,
            "username": user.username,
            "code": gift_code
        }
    )

    flash(
        f"Подарочный сертификат {gift_code} отменён. "
        f"С баланса списано {amount} ₽.",
        "success"
    )

    return redirect(
        url_for("admin.user_benefits", user_id=user.id)
    )


# Отмена обычного сертификата на курс

@admin_bp.route(
    "/users/<int:user_id>/certificate/<int:certificate_id>/cancel",
    methods=["POST"]
)
@login_required
@role_required("admin")
def cancel_user_certificate(user_id, certificate_id):
    user = User.query.get_or_404(user_id)

    certificate = Certificate.query.filter_by(
        id=certificate_id,
        buyer_id=user.id
    ).first_or_404()

    certificate.is_activated = False
    certificate.activation_date = None

    db.session.commit()

    log_action(
        "admin_cancel_certificate",
        "certificate",
        certificate.id,
        {
            "user_id": user.id,
            "username": user.username,
            "code": certificate.code
        }
    )

    flash(
        f"Сертификат {certificate.code} отменён.",
        "success"
    )

    return redirect(
        url_for("admin.user_benefits", user_id=user.id)
    )


# ==========================================
# УПРАВЛЕНИЕ КУЛИНАРНЫМИ КУРСАМИ
# ==========================================

@admin_bp.route("/courses", methods=["GET", "POST"])
@login_required
@role_required("admin")
def courses():
    form = CourseForm()
    if form.validate_on_submit():
        course = Course(
            title=form.title.data,
            price=form.price.data,
            duration_min=form.duration_min.data or 90,
            is_active=form.is_active.data,
        )
        db.session.add(course)
        db.session.commit()
        log_action("create_course", "course", course.id, {"title": course.title})
        flash("Курс добавлен", "success")
        return redirect(url_for("admin.courses"))

    all_courses = Course.query.order_by(Course.id).all()
    return render_template("admin/courses.html", form=form, courses=all_courses)


@admin_bp.route("/courses/<int:course_id>/toggle", methods=["POST"])
@login_required
@role_required("admin")
def toggle_course(course_id):
    course = Course.query.get_or_404(course_id)
    course.is_active = not course.is_active
    db.session.commit()
    log_action("toggle_course", "course", course.id, {"is_active": course.is_active})
    flash("Статус курса изменён", "info")
    return redirect(url_for("admin.courses"))