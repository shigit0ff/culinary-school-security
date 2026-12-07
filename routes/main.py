from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user

from models import db, Recipe, Booking, Certificate, PromoCode, GiftCertificate
from forms import PromoActivateForm, GiftActivateForm
from security import role_required, log_action

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    recipes = Recipe.query.filter_by(is_published=True).order_by(Recipe.created_at.desc()).limit(12).all()
    return render_template("main/index.html", recipes=recipes)


@main_bp.route("/cabinet")
@login_required
def cabinet():
    bookings = Booking.query.filter_by(client_id=current_user.id).order_by(Booking.booking_date.desc()).all()
    certificates = Certificate.query.filter_by(buyer_id=current_user.id).all()
    promo_form = PromoActivateForm()
    gift_form = GiftActivateForm()
    return render_template(
        "main/cabinet.html",
        bookings=bookings,
        certificates=certificates,
        promo_form=promo_form,
        gift_form=gift_form,
    )


@main_bp.route("/activate-promo", methods=["POST"])
@login_required
@role_required("client", "employee", "admin")
def activate_promo():
    form = PromoActivateForm()
    if form.validate_on_submit():
        code = form.code.data.strip().upper()
        # Транзакционная проверка уникальности / лимита использований
        promo = (
            PromoCode.query.filter_by(code=code)
            .with_for_update()
            .first()
        )
        if promo is None or not promo.is_valid():
            flash("Промокод недействителен или уже использован", "danger")
            log_action("promo_activate_fail", "promo_code", details={"code": code})
            return redirect(url_for("main.cabinet"))

        promo.current_uses += 1
        db.session.commit()
        log_action("promo_activate", "promo_code", promo.id, {"code": code, "discount": promo.discount_percent})
        flash(f"Промокод активирован! Скидка {promo.discount_percent}%", "success")
    return redirect(url_for("main.cabinet"))


@main_bp.route("/activate-gift", methods=["POST"])
@login_required
@role_required("client", "employee", "admin")
def activate_gift():
    form = GiftActivateForm()
    if form.validate_on_submit():
        code = form.code.data.strip().upper()
        gift = (
            GiftCertificate.query.filter_by(code=code, is_activated=False)
            .with_for_update()
            .first()
        )
        if gift is None:
            flash("Подарочный сертификат не найден или уже активирован", "danger")
            log_action("gift_activate_fail", details={"code": code})
            return redirect(url_for("main.cabinet"))

        from datetime import datetime
        gift.is_activated = True
        gift.activated_by = current_user.id
        gift.activated_at = datetime.utcnow()
        db.session.commit()
        log_action("gift_activate", "gift_certificate", gift.id, {"code": code, "amount": float(gift.amount)})
        flash(f"Подарочный сертификат на {gift.amount} ₽ активирован!", "success")
    return redirect(url_for("main.cabinet"))
