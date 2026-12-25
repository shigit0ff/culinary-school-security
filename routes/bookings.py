from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from datetime import datetime

from models import db, Booking, Course
from forms import BookingForm
from security import role_required, log_action

bookings_bp = Blueprint("bookings", __name__, url_prefix="/bookings")


@bookings_bp.route("/create", methods=["GET", "POST"])
@login_required
@role_required("client", "employee", "admin")
def create():
    form = BookingForm()
    courses = Course.query.filter_by(is_active=True).order_by(Course.price).all()
    form.course_id.choices = [
        (c.id, f"{c.title} — {c.price} ₽ ({c.duration_min} мин)")
        for c in courses
    ]

    if form.validate_on_submit():
        course = db.session.get(Course, form.course_id.data)
        if not course:
            flash("Курс не найден", "danger")
            return redirect(url_for("bookings.create"))

        # скидка из промокода применяется автоматически
        discount = current_user.discount_percent or 0
        price = round(float(course.price) * (100 - discount) / 100, 2)

        status = "confirmed"
        if form.pay_with_balance.data:
            if float(current_user.balance or 0) < price:
                flash("Недостаточно средств на балансе", "danger")
                return redirect(url_for("bookings.create"))
            current_user.balance = float(current_user.balance or 0) - price
            status = "paid"

        booking = Booking(
            client_id=current_user.id,
            course_id=course.id,
            booking_date=form.booking_date.data,
            price=price,
            status=status,
        )
        db.session.add(booking)
        db.session.commit()
        log_action("create_booking", "booking", booking.id, {
            "course_id": booking.course_id,
            "price": price,
            "date": booking.booking_date.isoformat(),
        })
        flash(f"Курс «{course.title}» забронирован за {price} ₽", "success")
        return redirect(url_for("main.cabinet"))

    # минимальная дата для календаря (прошлые даты недоступны)
    min_date = datetime.now().strftime("%Y-%m-%dT%H:%M")

    return render_template("bookings/create.html", form=form, min_date=min_date)


@bookings_bp.route("/<int:booking_id>/cancel", methods=["POST"])
@login_required
def cancel(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    # Клиент может отменить только своё; сотрудник/админ — любое
    if booking.client_id != current_user.id and not current_user.has_role("employee", "admin"):
        flash("Недостаточно прав", "danger")
        return redirect(url_for("main.cabinet"))

    if booking.status == "cancelled":
        flash("Бронирование уже отменено", "info")
        return redirect(url_for("main.cabinet"))

    # возврат денег на баланс, если курс был оплачен
    if booking.status == "paid":
        client = booking.client
        client.balance = float(client.balance or 0) + float(booking.price or 0)
        flash("Бронирование отменено, средства возвращены на баланс", "info")
    else:
        flash("Бронирование отменено", "info")

    booking.status = "cancelled"
    db.session.commit()
    log_action("cancel_booking", "booking", booking.id)
    return redirect(url_for("main.cabinet"))