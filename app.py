"""
Защищённая ИС «Кулинарная школа»
Этапы 2–4: CRUD, защита, тестирование.
"""
import os
from flask import Flask, render_template
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect

from config import Config
from models import db, User
from routes.auth import auth_bp
from routes.main import main_bp
from routes.recipes import recipes_bp
from routes.bookings import bookings_bp
from routes.admin import admin_bp
from routes.employee import employee_bp  # НОВОЕ


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # --- Расширения ---
    db.init_app(app)
    csrf = CSRFProtect(app)

    login_manager = LoginManager()
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Для доступа необходимо войти"
    login_manager.login_message_category = "warning"
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # --- Blueprints ---
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(recipes_bp)
    app.register_blueprint(bookings_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(employee_bp)  # НОВОЕ

    # --- Обработчики ошибок ---
    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('404.html'), 404

    # --- CLI ---
    @app.cli.command("init-db")
    def init_db():
        """Создать таблицы."""
        db.create_all()
        print("Таблицы созданы.")

    return app


app = create_app()

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True, host="0.0.0.0", port=5000)