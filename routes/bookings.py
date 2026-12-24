from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from datetime import datetime

from models import db, Booking, Workstation
from forms import BookingForm
from security import role_required, log_action

bookings_bp = Blueprint("bookings", __name__, url_prefix="/bookings")


@bookings_bp.route("/create", methods=["GET", "POST"])
@login_required
@role_required("client", "employee", "admin")
def create():
    form = BookingForm()
    stations = Workstation.query.filter_by(is_active=True).order_by(Workstation.station_number).all()
    form.station_id.choices = [(s.id, f"Стол №{s.station_number} (вместимость {s.capacity})") for s in stations]

    if form.validate_on_submit():
        booking = Booking(
            client_id=current_user.id,
            station_id=form.station_id.data,
            booking_date=form.booking_date.data,
            status="confirmed",
        )
        db.session.add(booking)
        db.session.commit()
        log_action("create_booking", "booking", booking.id, {
            "station_id": booking.station_id,
            "date": booking.booking_date.isoformat(),
        })
        flash("Бронирование создано", "success")
        return redirect(url_for("main.cabinet"))

    # <-- НОВОЕ: минимальная дата для календаря (прошлые даты недоступны)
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
    booking.status = "cancelled"
    db.session.commit()
    log_action("cancel_booking", "booking", booking.id)
    flash("Бронирование отменено", "info")
    return redirect(url_for("main.cabinet"))