"""Seed script for products table (Layer 5: FEAT-017)."""

import sqlite3
import sys

from shopbot.db import get_connection, init_db


SAMPLE_PRODUCTS = [
    {
        "name": "Wireless Mouse",
        "price": 29.99,
        "stock_quantity": 50,
        "description": (
            "Lightweight ergonomic wireless mouse with 2.4GHz receiver, "
            "18-month battery life."
        ),
    },
    {
        "name": "USB-C Hub",
        "price": 49.99,
        "stock_quantity": 30,
        "description": (
            "7-in-1 USB-C hub with HDMI, USB 3.0, SD card reader, and "
            "power delivery up to 100W."
        ),
    },
    {
        "name": "Mechanical RGB-Keyboard",
        "price": 149.99,
        "stock_quantity": 15,
        "description": (
            "Cherry MX mechanical keyboard with aluminum frame and RGB backlight."
        ),
    },
    {
        "name": "USB-C Cable",
        "price": 12.99,
        "stock_quantity": 100,
        "description": (
            "2-meter braided USB-C to USB-C cable, rated for 240W power delivery."
        ),
    },
    {
        "name": "Laptop Stand",
        "price": 39.99,
        "stock_quantity": 0,
        "description": (
            "Adjustable aluminum laptop stand compatible with laptops 11–17 inches."
        ),
    },
    {
        "name": "Wireless Charger",
        "price": 34.99,
        "stock_quantity": 45,
        "description": (
            "Fast-charge wireless charging pad, Qi certified, works with all phones."
        ),
    },
    {
        "name": "HDMI Cable",
        "price": 9.99,
        "stock_quantity": 200,
        "description": (
            "High-speed HDMI 2.1 cable, 3 meters, supports 4K@60Hz and HDR."
        ),
    },
    {
        "name": "Monitor Arm",
        "price": 89.99,
        "stock_quantity": 8,
        "description": "Single monitor arm with full articulation, VESA 75/100mm.",
    },
]


def main(conn: sqlite3.Connection | None = None) -> int:
    """Populate products table with sample data. Idempotent.

    Args:
        conn: Optional database connection. If None, get_connection() is called.

    Returns:
        0 on success (all products processed).
        1 on error (DB locked, corrupt, or unrecoverable failure).
    """
    print("ShopBot Seed Script")
    print("===================\n")

    if conn is None:
        try:
            init_db()
        except Exception as e:
            print(f"Error: Failed to initialize database: {e}", file=sys.stderr)
            return 1

        conn = get_connection()
        should_close_conn = True
    else:
        should_close_conn = False

    try:
        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_products_name ON products(name)"
        )
        conn.commit()
    except sqlite3.OperationalError as e:
        print(f"Error: {e}", file=sys.stderr)
        if should_close_conn:
            conn.close()
        return 1

    print("Inserting sample products...\n")

    inserted_count = 0
    skipped_count = 0
    error_count = 0

    for product in SAMPLE_PRODUCTS:
        name = product["name"]
        price = product["price"]
        stock_quantity = product["stock_quantity"]
        description = product["description"]

        try:
            conn.execute("BEGIN")

            cursor = conn.execute("SELECT id FROM products WHERE name = ?", (name,))
            existing = cursor.fetchone()

            if existing:
                conn.rollback()
                skipped_count += 1
                print(f"[SKIP]   {name} (already exists)", flush=True)
            else:
                conn.execute(
                    "INSERT INTO products (name, price, stock_quantity, description) "
                    "VALUES (?, ?, ?, ?)",
                    (name, price, stock_quantity, description),
                )
                conn.commit()

                cursor = conn.execute("SELECT id FROM products WHERE name = ?", (name,))
                product_id = cursor.fetchone()[0]

                inserted_count += 1
                print(
                    f"[INSERT] {name} (ID: {product_id}, ${price}, "
                    f"{stock_quantity} in stock)",
                    flush=True,
                )
        except sqlite3.IntegrityError:
            conn.rollback()
            skipped_count += 1
            print(f"[SKIP]   {name} (already exists)", flush=True)
        except sqlite3.OperationalError as e:
            conn.rollback()
            if "locked" in str(e).lower():
                error_count += 1
                print(f"[ERROR]  {name}: Database locked", flush=True)
            else:
                error_count += 1
                print(f"[ERROR]  {name}: {e}", flush=True)
        except Exception as e:
            conn.rollback()
            error_count += 1
            print(f"[ERROR]  {name}: {e}", flush=True)

    print("\nSummary:")
    print("--------")
    print(f"Inserted: {inserted_count} products")
    print(f"Skipped: {skipped_count} products (already exist)")
    if error_count > 0:
        print(f"Errors: {error_count} product(s)")

    cursor = conn.execute("SELECT COUNT(*) FROM products")
    db_total = cursor.fetchone()[0]
    print(f"Total:    {db_total} products in database")

    if should_close_conn:
        conn.close()

    return 1 if error_count > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
