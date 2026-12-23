from urllib.parse import urlparse

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user

from models import db, User
from forms import LoginForm, RegisterForm, ChangePasswordForm
from security import log_action

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data).first():
            flash("Логин уже занят", "danger")
            return render_template("auth/register.html", form=form)
        if User.query.filter_by(email=form.email.data).first():
            flash("Email уже зарегистрирован", "danger")
            return render_template("auth/register.html", form=form)

        user = User(
            username=form.username.data.strip(),
            email=form.email.data.strip().lower(),
            full_name=form.full_name.data.strip(),
            role="client",
        )
        user.set_password(form.password.data)
        if form.phone.data:
            user.set_phone(form.phone.data.strip())

        db.session.add(user)
        db.session.commit()
        log_action("register", "user", user.id)
        flash("Регистрация успешна. Войдите в систему.", "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data.strip()).first()
        if user is None or not user.check_password(form.password.data):
            log_action("login_failed", details={"username": form.username.data})
            flash("Неверный логин или пароль", "danger")
            return render_template("auth/login.html", form=form)
        if not user.is_active:
            flash("Учётная запись отключена", "danger")
            return render_template("auth/login.html", form=form)

        login_user(user, remember=False)
        log_action("login", "user", user.id)
        flash(f"Добро пожаловать, {user.full_name}!", "success")
        # Защита от open redirect: разрешаем только относительные пути
        next_page = request.args.get("next")
        if not next_page or urlparse(next_page).netloc or not next_page.startswith("/"):
            next_page = url_for("main.index")
        return redirect(next_page)
    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    log_action("logout", "user", current_user.id)
    logout_user()
    flash("Вы вышли из системы", "info")
    return redirect(url_for("main.index"))


@auth_bp.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.old_password.data):
            log_action("change_password_failed", "user", current_user.id)
            flash("Неверный текущий пароль", "danger")
        else:
            current_user.set_password(form.new_password.data)
            db.session.commit()
            log_action("change_password", "user", current_user.id)
            flash("Пароль успешно изменён", "success")
            return redirect(url_for("main.cabinet"))
    return render_template("auth/change_password.html", form=form)