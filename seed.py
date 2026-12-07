"""
Заполнение БД тестовыми данными (≥ 5000 записей в основной таблице).
Запуск: flask --app app shell < seed.py   или   python seed.py
"""
import os
import sys
import random
import string
from datetime import datetime, timedelta

from faker import Faker

# Добавляем путь проекта
sys.path.insert(0, os.path.dirname(__file__))

from app import create_app
from models import (
    db, User, Recipe, Workstation, Booking,
    Certificate, PromoCode, GiftCertificate, AuditLog
)
from security import encrypt_phone

fake = Faker("ru_RU")
app = create_app()


def random_code(length=8):
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=length))


def seed():
    with app.app_context():
        db.drop_all()
        db.create_all()
        print("Таблицы пересозданы.")

        # --- Пользователи ---
        admin = User(username="admin", email="admin@culinary.local", full_name="Администратор Системы", role="admin")
        admin.set_password("Admin123!")
        admin.phone_encrypted = encrypt_phone("+79001234567")

        employee = User(username="chef", email="chef@culinary.local", full_name="Иван Поваров", role="employee")
        employee.set_password("Chef123!")
        employee.phone_encrypted = encrypt_phone("+79007654321")

        client = User(username="client", email="client@culinary.local", full_name="Мария Ученикова", role="client")
        client.set_password("Client123!")
        client.phone_encrypted = encrypt_phone("+79001112233")

        db.session.add_all([admin, employee, client])
        db.session.commit()
        print("Базовые пользователи созданы (admin/Admin123!, chef/Chef123!, client/Client123!).")

        # Дополнительные клиенты
        clients = []
        for i in range(50):
            u = User(
                username=f"user{i}",
                email=f"user{i}@example.com",
                full_name=fake.name(),
                role="client",
            )
            u.set_password("Password1!")
            if random.random() > 0.3:
                u.phone_encrypted = encrypt_phone(fake.phone_number())
            clients.append(u)
        db.session.add_all(clients)
        db.session.commit()
        print(f"Клиентов: {len(clients) + 1}")

        all_clients = User.query.filter_by(role="client").all()
        authors = User.query.filter(User.role.in_(["employee", "admin"])).all()

        # --- Рабочие места ---
        stations = [Workstation(station_number=i, capacity=random.randint(1, 4)) for i in range(1, 21)]
        db.session.add_all(stations)
        db.session.commit()
        print(f"Столов: {len(stations)}")

        # --- Рецепты (≥ 5000) ---
        print("Генерация рецептов...")
        recipes = []
        titles_base = [
            "Борщ", "Оливье", "Цезарь", "Паста карбонара", "Стейк", "Суши", "Рамен",
            "Тирамису", "Чизкейк", "Плов", "Шаверма", "Пицца", "Лазанья", "Гаспачо",
            "Том-ям", "Кимчи", "Рататуй", "Фо-бо", "Паэлья", "Крок-месье",
        ]
        for i in range(5200):
            base = random.choice(titles_base)
            recipes.append(Recipe(
                title=f"{base} #{i + 1}",
                description=fake.text(max_nb_chars=200),
                ingredients=", ".join(fake.words(nb=8)),
                cook_time_min=random.randint(15, 180),
                author_id=random.choice(authors).id,
                is_published=random.random() > 0.05,
                created_at=fake.date_time_between(start_date="-2y", end_date="now"),
            ))
            if len(recipes) >= 500:
                db.session.bulk_save_objects(recipes)
                db.session.commit()
                recipes = []
                print(f"  ... {i + 1}")
        if recipes:
            db.session.bulk_save_objects(recipes)
            db.session.commit()
        print(f"Рецептов: {Recipe.query.count()}")

        # --- Бронирования ---
        print("Генерация бронирований...")
        station_ids = [s.id for s in Workstation.query.all()]
        bookings = []
        for i in range(3000):
            bookings.append(Booking(
                client_id=random.choice(all_clients).id,
                station_id=random.choice(station_ids),
                booking_date=fake.date_time_between(start_date="-6m", end_date="+2m"),
                status=random.choice(["confirmed", "confirmed", "cancelled", "completed"]),
            ))
            if len(bookings) >= 500:
                db.session.bulk_save_objects(bookings)
                db.session.commit()
                bookings = []
        if bookings:
            db.session.bulk_save_objects(bookings)
            db.session.commit()
        print(f"Бронирований: {Booking.query.count()}")

        # --- Сертификаты ---
        certs = []
        for i in range(500):
            certs.append(Certificate(
                code=random_code(10),
                buyer_id=random.choice(all_clients).id,
                course_name=random.choice(["Базовый курс", "Суши-мастер", "Кондитер", "Гриль"]),
                is_activated=random.random() > 0.4,
                price=random.choice([3000, 5000, 8000, 12000]),
            ))
        db.session.bulk_save_objects(certs)
        db.session.commit()
        print(f"Сертификатов: {Certificate.query.count()}")

        # --- Промокоды ---
        promos = []
        for i in range(200):
            promos.append(PromoCode(
                code=f"PROMO{random_code(6)}",
                discount_percent=random.choice([5, 10, 15, 20, 25]),
                max_uses=random.randint(1, 100),
                current_uses=0,
                is_active=True,
                valid_to=datetime.utcnow() + timedelta(days=random.randint(30, 365)),
            ))
        db.session.bulk_save_objects(promos)
        db.session.commit()
        print(f"Промокодов: {PromoCode.query.count()}")

        # --- Подарочные сертификаты ---
        gifts = []
        for i in range(150):
            gifts.append(GiftCertificate(
                code=f"GIFT{random_code(8)}",
                amount=random.choice([1000, 2000, 3000, 5000]),
                is_activated=False,
            ))
        db.session.bulk_save_objects(gifts)
        db.session.commit()
        print(f"Подарочных сертификатов: {GiftCertificate.query.count()}")

        print("\n✅ Seed завершён успешно.")
        print("Логины для теста:")
        print("  admin / Admin123!")
        print("  chef  / Chef123!")
        print("  client / Client123!")


if __name__ == "__main__":
    seed()
