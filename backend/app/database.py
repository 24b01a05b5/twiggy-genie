
import os
import sqlite3
from pathlib import Path
from contextlib import contextmanager

DB_PATH = Path(os.getenv(
    "TWIGGY_DB_PATH",
    str(Path(__file__).resolve().parents[1] / "twiggy.db")
))


@contextmanager
def get_db():
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with get_db() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT UNIQUE,
                password_hash TEXT,
                diet TEXT NOT NULL DEFAULT 'nonveg',
                allergens TEXT NOT NULL DEFAULT '[]',
                city TEXT NOT NULL,
                budget REAL NOT NULL DEFAULT 500,
                address TEXT,
                lat REAL,
                lng REAL
            );

            CREATE TABLE IF NOT EXISTS tokens (
                token_hash TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                expires_at INTEGER NOT NULL,
                FOREIGN KEY (user_id)
                    REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS cart_items (
                user_id TEXT NOT NULL,
                dish_id TEXT NOT NULL,
                quantity INTEGER NOT NULL
                    CHECK (quantity > 0),
                PRIMARY KEY (user_id, dish_id),
                FOREIGN KEY (user_id)
                    REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS order_previews (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                cart_snapshot TEXT NOT NULL,
                total REAL NOT NULL,
                expires_at INTEGER NOT NULL,
                used INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (user_id)
                    REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS orders (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                restaurant_id TEXT NOT NULL,
                items TEXT NOT NULL,
                total REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'PLACED',
                created_at INTEGER NOT NULL,
                eta_minutes INTEGER NOT NULL,
                FOREIGN KEY (user_id)
                    REFERENCES users(id)
            );
        """)
