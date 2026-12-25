"""
Панель сотрудника: выдача сертификатов и промокодов,
бронирование курса за клиента, управление рецептами.
"""
import secrets
from datetime import datetime

from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user

from models import db, User, Course, Booking, GiftCertificate, PromoCode, Recipe
from forms import IssueGiftForm, IssuePromoForm, EmployeeBookingForm, RecipeForm
from security import role_required, log_action

employee_bp = Blueprint("employee", __name__, url_prefix="/employee")


@employee_bp.route("/")
@login_required
@role_required("employee", "admin")
def dashboard():
    stats = {
        "my_gifts": GiftCertificate.query.filter_by(issued_by=current_user.id).count(),
        "my_promos": PromoCode.query.filter_by(issued_by=current_user.id).count(),
        "bookings": Booking.query.count(),
        "clients": User.query.filter_by(role="client").count(),
        "courses": Course.query.filter_by(is_active=True).count(),
    }
    return render_template("employee/dashboard.html", stats=stats)


# --- Выдача подарочных сертификатов ---
@employee_bp.route("/gifts", methods=["GET", "POST"])
@login_required
@role_required("employee", "admin")
def gifts():
    form = IssueGiftForm()
    if form.validate_on_submit():
        code = "GIFT" + secrets.token_hex(4).upper()
        cert = GiftCertificate(
            code=code,
            amount=form.amount.data,
            issued_by=current_user.id,
        )
        db.session.add(cert)
        db.session.commit()
        log_action("issue_gift", "gift_certificate", cert.id,
                   {"code": code, "amount": form.amount.data})
        flash(f"Сертификат {code} на {form.amount.data} ₽ выдан", "success")
        return redirect(url_for("employee.gifts"))

    certs = GiftCertificate.query.order_by(GiftCertificate.id.desc()).limit(20).all()
    return render_template("employee/gifts.html", form=form, certificates=certs)


# --- Создание промокодов ---
@employee_bp.route("/promos", methods=["GET", "POST"])
@login_required
@role_required("employee", "admin")
def promos():
    form = IssuePromoForm()
    if form.validate_on_submit():
        code = (form.code.data or "").strip().upper() or ("PROMO" + secrets.token_hex(3).upper())
        if PromoCode.query.filter_by(code=code).first():
            flash("Такой промокод уже существует", "danger")
        else:
            promo = PromoCode(
                code=code,
                discount_percent=form.discount_percent.data,
                max_uses=form.max_uses.data,
                issued_by=current_user.id,
            )
            db.session.add(promo)
            db.session.commit()
            log_action("issue_promo", "promo_code", promo.id,
                       {"code": code, "discount": form.discount_percent.data})
            flash(f"Промокод {code} ({form.discount_percent.data}%) создан", "success")
        return redirect(url_for("employee.promos"))

    all_promos = PromoCode.query.order_by(PromoCode.id.desc()).limit(20).all()
    return render_template("employee/promos.html", form=form, promos=all_promos)


# --- Бронирование курса за клиента ---
@employee_bp.route("/book", methods=["GET", "POST"])
@login_required
@role_required("employee", "admin")
def book():
    form = EmployeeBookingForm()
    form.user_id.choices = [
        (u.id, f"{u.full_name} (@{u.username})")
        for u in User.query.filter_by(role="client", is_active=True)
        .order_by(User.full_name)
    ]
    form.course_id.choices = [
        (c.id, f"{c.title} — {c.price} ₽")
        for c in Course.query.filter_by(is_active=True).order_by(Course.price)
    ]

    if form.validate_on_submit():
        client = db.session.get(User, form.user_id.data)
        course = db.session.get(Course, form.course_id.data)
        if not client or not course:
            flash("Клиент или курс не найдены", "danger")
            return redirect(url_for("employee.book"))

        discount = client.discount_percent or 0
        price = round(float(course.price) * (100 - discount) / 100, 2)

        status = "confirmed"
        if form.pay_with_balance.data:
            if float(client.balance or 0) < price:
                flash(f"У клиента недостаточно средств "
                      f"(баланс {client.balance} ₽, нужно {price} ₽)", "danger")
                return redirect(url_for("employee.book"))
            client.balance = float(client.balance or 0) - price
            status = "paid"

        booking = Booking(
            client_id=client.id,
            course_id=course.id,
            booking_date=form.booking_date.data,
            price=price,
            status=status,
        )
        db.session.add(booking)
        db.session.commit()
        log_action("employee_booking", "booking", booking.id,
                   {"client_id": client.id, "course_id": course.id, "price": price})
        flash(f"Клиенту {client.full_name} забронирован курс «{course.title}»", "success")
        return redirect(url_for("employee.book"))

    recent = Booking.query.order_by(Booking.id.desc()).limit(10).all()
    min_date = datetime.now().strftime("%Y-%m-%dT%H:%M")
    return render_template("employee/book.html", form=form, bookings=recent, min_date=min_date)


# --- Рецепты: список ---
@employee_bp.route("/recipes")
@login_required
@role_required("employee", "admin")
def recipes():
    all_recipes = Recipe.query.order_by(Recipe.id.desc()).all()
    return render_template("employee/recipes.html", recipes=all_recipes)


# --- Рецепты: добавление и редактирование ---
@employee_bp.route("/recipes/new", methods=["GET", "POST"])
@employee_bp.route("/recipes/<int:recipe_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("employee", "admin")
def recipe_form(recipe_id=None):
    recipe = db.session.get(Recipe, recipe_id) if recipe_id else None
    if recipe_id and not recipe:
        flash("Рецепт не найден", "danger")
        return redirect(url_for("employee.recipes"))

    form = RecipeForm(obj=recipe)
    if form.validate_on_submit():
        if not recipe:
            recipe = Recipe(author_id=current_user.id)
            db.session.add(recipe)
        form.populate_obj(recipe)
        db.session.commit()
        log_action("save_recipe", "recipe", recipe.id, {"title": recipe.title})
        flash("Рецепт сохранён", "success")
        return redirect(url_for("employee.recipes"))

    return render_template("employee/recipe_form.html", form=form, recipe=recipe)