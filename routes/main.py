from datetime import datetime

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from models import (
    db, Recipe, Booking, Certificate,
    PromoCode, GiftCertificate, PromoRedemption
)
from forms import PromoActivateForm, GiftActivateForm
from security import role_required, log_action

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    recipes = (
        Recipe.query
        .filter_by(is_published=True)
        .order_by(Recipe.created_at.desc())
        .limit(12)
        .all()
    )
    return render_template("main/index.html", recipes=recipes)


@main_bp.route("/cabinet")
@login_required
def cabinet():
    bookings = (
        Booking.query
        .filter_by(client_id=current_user.id)
        .order_by(Booking.booking_date.desc())
        .all()
    )

    certificates = Certificate.query.filter_by(
        buyer_id=current_user.id
    ).all()

    gift_certificates = (
        GiftCertificate.query
        .filter_by(
            activated_by=current_user.id,
            is_activated=True
        )
        .order_by(GiftCertificate.activated_at.desc())
        .all()
    )

    promo_redemptions = (
        PromoRedemption.query
        .filter_by(user_id=current_user.id)
        .order_by(PromoRedemption.redeemed_at.desc())
        .all()
    )

    promo_form = PromoActivateForm()
    gift_form = GiftActivateForm()

    return render_template(
        "main/cabinet.html",
        bookings=bookings,
        certificates=certificates,
        gift_certificates=gift_certificates,
        promo_redemptions=promo_redemptions,
        promo_form=promo_form,
        gift_form=gift_form
    )


@main_bp.route("/activate-promo", methods=["POST"])
@login_required
@role_required("client", "employee", "admin")
def activate_promo():
    form = PromoActivateForm()

    if not form.validate_on_submit():
        flash("Введите корректный промокод.", "danger")
        return redirect(url_for("main.cabinet"))

    code = form.code.data.strip().upper()

    promo = (
        PromoCode.query
        .filter_by(code=code)
        .with_for_update()
        .first()
    )

    if promo is None or not promo.is_valid():
        flash(
            "Промокод не найден, недействителен или срок его действия истёк.",
            "danger"
        )
        log_action(
            "promo_activate_fail",
            "promo_code",
            details={"code": code}
        )
        return redirect(url_for("main.cabinet"))

    already_used = PromoRedemption.query.filter_by(
        user_id=current_user.id,
        promo_id=promo.id
    ).first()

    if already_used:
        flash("Вы уже активировали этот промокод!", "warning")
        return redirect(url_for("main.cabinet"))

    try:
        redemption = PromoRedemption(
            user_id=current_user.id,
            promo_id=promo.id
        )

        promo.current_uses += 1
        # Сохраняем скидку пользователю
        current_user.discount_percent = promo.discount_percent

        db.session.add(redemption)
        db.session.commit()

        log_action(
            "promo_activate",
            "promo_code",
            promo.id,
            {
                "code": code,
                "discount": promo.discount_percent
            }
        )

        flash(
            f"Промокод {code} успешно активирован! "
            f"Ваша скидка составляет {promo.discount_percent}%.",
            "success"
        )

    except Exception:
        db.session.rollback()
        flash(
            "Не удалось активировать промокод. Попробуйте ещё раз.",
            "danger"
        )

    return redirect(url_for("main.cabinet"))


@main_bp.route("/activate-gift", methods=["POST"])
@login_required
@role_required("client", "employee", "admin")
def activate_gift():
    form = GiftActivateForm()

    if not form.validate_on_submit():
        flash("Введите корректный код сертификата.", "danger")
        return redirect(url_for("main.cabinet"))

    code = form.code.data.strip().upper()

    gift = (
        GiftCertificate.query
        .filter_by(code=code, is_activated=False)
        .with_for_update()
        .first()
    )

    if gift is None:
        flash(
            "Сертификат не найден или уже был активирован.",
            "danger"
        )
        log_action(
            "gift_activate_fail",
            "gift_certificate",
            details={"code": code}
        )
        return redirect(url_for("main.cabinet"))

    try:
        gift.is_activated = True
        gift.activated_by = current_user.id
        gift.activated_at = datetime.utcnow()

        # Добавляем сумму на баланс пользователя
        current_user.balance = float(current_user.balance or 0) + float(gift.amount)

        db.session.commit()

        log_action(
            "gift_activate",
            "gift_certificate",
            gift.id,
            {
                "code": code,
                "amount": float(gift.amount)
            }
        )

        flash(
            f"Поздравляем! Подарочный сертификат "
            f"на {gift.amount} ₽ успешно активирован! "
            f"Баланс: {current_user.balance} ₽",
            "success"
        )

    except Exception:
        db.session.rollback()
        flash(
            "Не удалось активировать сертификат. Попробуйте ещё раз.",
            "danger"
        )

    return redirect(url_for("main.cabinet"))