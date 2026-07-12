import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("budget.db")


def get_db_connection():
    """Create a SQLite connection with dictionary-like rows."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create application tables and safely add newer columns if needed."""
    conn = get_db_connection()

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS income_settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            month TEXT NOT NULL UNIQUE,
            expected_income REAL NOT NULL DEFAULT 0
        )
        """
    )

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            type TEXT NOT NULL CHECK(type IN ('income', 'expense', 'savings', 'investment')),
            monthly_budget REAL NOT NULL DEFAULT 0
        )
        """
    )

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            transaction_date TEXT NOT NULL,
            description TEXT NOT NULL,
            category_id INTEGER,
            type TEXT NOT NULL CHECK(type IN ('income', 'expense', 'savings', 'investment')),
            amount REAL NOT NULL,
            notes TEXT,
            FOREIGN KEY(category_id) REFERENCES categories(id)
        )
        """
    )

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS recurring_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            category_id INTEGER,
            type TEXT NOT NULL CHECK(type IN ('income', 'expense', 'savings', 'investment')),
            amount REAL NOT NULL,
            day_of_month INTEGER NOT NULL CHECK(day_of_month BETWEEN 1 AND 31),
            notes TEXT,
            active INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY(category_id) REFERENCES categories(id)
        )
        """
    )

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_profile (
            id INTEGER PRIMARY KEY,
            employment_status TEXT,
            income_type TEXT,
            pay_frequency TEXT,
            profile_completed INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    transaction_columns = [row[1] for row in conn.execute("PRAGMA table_info(transactions)").fetchall()]
    if "generated_from_recurring_id" not in transaction_columns:
        conn.execute("ALTER TABLE transactions ADD COLUMN generated_from_recurring_id INTEGER")

    conn.commit()
    conn.close()
