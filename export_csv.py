"""
Экспорт данных из SQLite в CSV для загрузки в Yandex DataLens.
Запуск: python export_csv.py
"""
import os
import csv
from app import create_app, db
from models import Recipe, Booking, PromoCode

app = create_app()

EXPORT_DIR = "csv_export"


def export_table(query, filename, headers, row_mapper):
    os.makedirs(EXPORT_DIR, exist_ok=True)
    path = os.path.join(EXPORT_DIR, filename)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for row in query:
            writer.writerow(row_mapper(row))
    print(f"✓ {path}")



with app.app_context():

    # 1. Рецепты
    export_table(
        Recipe.query.limit(50).all(),
        "recipes.csv",
        ["id", "title", "cook_time_min", "author_id"],
        lambda r: [
            r.id,
            r.title,
            r.cook_time_min,
            r.author_id
        ],
    )

    # 2. Бронирования
    export_table(
        Booking.query.all(),
        "bookings.csv",
        ["id", "client_id", "station_id", "booking_date", "status"],
        lambda b: [
            b.id,
            b.client_id,
            b.station_id,
            b.booking_date,
            b.status
        ],
    )

    # 3. Промокоды
    export_table(
        PromoCode.query.all(),
        "promos.csv",
        ["id", "code", "discount_percent", "max_uses", "current_uses"],
        lambda p: [
            p.id,
            p.code,
            p.discount_percent,
            p.max_uses,
            p.current_uses
        ],
    )

print("\nГотово! Папка csv_export создана.")
