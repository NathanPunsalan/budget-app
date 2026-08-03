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

    transaction_columns = [
        row[1]
        for row in conn.execute(
            "PRAGMA table_info(transactions)"
        ).fetchall()
    ]

    if "generated_from_recurring_id" not in transaction_columns:
        conn.execute(
            """
            ALTER TABLE transactions
            ADD COLUMN generated_from_recurring_id INTEGER
            """
        )

    financial_profile_columns = [
        row[1]
        for row in conn.execute(
            "PRAGMA table_info(financial_profile)"
        ).fetchall()
    ]

    if "expected_monthly_income" not in financial_profile_columns:
        conn.execute(
            """
            ALTER TABLE financial_profile
            ADD COLUMN expected_monthly_income REAL
            """
        )

    if "housing_type" not in financial_profile_columns:
        conn.execute(
            """
            ALTER TABLE financial_profile
            ADD COLUMN housing_type TEXT
            """
        )

    if "primary_financial_goal" not in financial_profile_columns:
        conn.execute(
            """
            ALTER TABLE financial_profile
            ADD COLUMN primary_financial_goal TEXT
            """
        )

    if "has_emergency_fund" not in financial_profile_columns:
        conn.execute(
            """
            ALTER TABLE financial_profile
            ADD COLUMN has_emergency_fund INTEGER
            """
        )

    if "emergency_fund_balance" not in financial_profile_columns:
        conn.execute(
            """
            ALTER TABLE financial_profile
            ADD COLUMN emergency_fund_balance REAL
            """
        )

    if "budgeting_experience" not in financial_profile_columns:
        conn.execute(
            """
            ALTER TABLE financial_profile
            ADD COLUMN budgeting_experience TEXT
            """
        )

    if "risk_tolerance" not in financial_profile_columns:
        conn.execute(
            """
            ALTER TABLE financial_profile
            ADD COLUMN risk_tolerance TEXT
            """
        )

    if "target_savings_rate" not in financial_profile_columns:
        conn.execute(
            """
            ALTER TABLE financial_profile
            ADD COLUMN target_savings_rate REAL
            """
        )

    if "contributes_to_retirement" not in financial_profile_columns:
        conn.execute(
            """
            ALTER TABLE financial_profile
            ADD COLUMN contributes_to_retirement INTEGER
            """
        )

    if "monthly_retirement_contribution" not in financial_profile_columns:
        conn.execute(
            """
            ALTER TABLE financial_profile
            ADD COLUMN monthly_retirement_contribution REAL
            """
        )

    if "primary_financial_concern" not in financial_profile_columns:
        conn.execute(
            """
            ALTER TABLE financial_profile
            ADD COLUMN primary_financial_concern TEXT
            """
        )

    conn.commit()
    conn.close()

def save_financial_profile(
        employment_status,
        income_type,
        pay_frequency,
):
    """Create or update the user's financial profile."""

    conn = get_db_connection()

    conn.execute(
        """
        INSERT INTO financial_profile (
            id,
            employment_status,
            income_type,
            pay_frequency,
            updated_at
            )
        VALUES (1, ?, ?, ?, CURRENT_TIMESTAMP)

        ON CONFLICT(id) DO UPDATE SET
            employment_status = excluded.employment_status,
            income_type = excluded.income_type,
            pay_frequency = excluded.pay_frequency,
            updated_at = CURRENT_TIMESTAMP
        """,
        (
            employment_status,
            income_type,
            pay_frequency,
        )
    )

    conn.commit()
    conn.close()

def save_financial_profile_step2(
    expected_monthly_income,
    housing_type,
    primary_financial_goal,
    has_emergency_fund,
    emergency_fund_balance,
):
    """Save the user's Step 2 financial profile information."""

    conn = get_db_connection()

    conn.execute(
        """
        INSERT INTO financial_profile (
            id,
            expected_monthly_income,
            housing_type,
            primary_financial_goal,
            has_emergency_fund,
            emergency_fund_balance,
            updated_at
        )
        VALUES (1, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)

        ON CONFLICT(id) DO UPDATE SET
            expected_monthly_income = excluded.expected_monthly_income,
            housing_type = excluded.housing_type,
            primary_financial_goal = excluded.primary_financial_goal,
            has_emergency_fund = excluded.has_emergency_fund,
            emergency_fund_balance = excluded.emergency_fund_balance,
            updated_at = CURRENT_TIMESTAMP
        """,
        (
            expected_monthly_income,
            housing_type,
            primary_financial_goal,
            has_emergency_fund,
            emergency_fund_balance,
        ),
    )

    conn.commit()
    conn.close()

def save_financial_profile_step3(
    budgeting_experience,
    risk_tolerance,
    target_savings_rate,
    contributes_to_retirement,
    monthly_retirement_contribution,
    primary_financial_concern,
):
    """Save the user's Step 3 financial preference information."""

    conn = get_db_connection()

    conn.execute(
        """
        INSERT INTO financial_profile (
            id,
            budgeting_experience,
            risk_tolerance,
            target_savings_rate,
            contributes_to_retirement,
            monthly_retirement_contribution,
            primary_financial_concern,
            updated_at
        )
        VALUES (1, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        
        ON CONFLICT(id) DO UPDATE SET
            budgeting_experience = excluded.budgeting_experience,
            risk_tolerance = excluded.risk_tolerance,
            target_savings_rate = excluded.target_savings_rate,
            contributes_to_retirement = excluded.contributes_to_retirement,
            monthly_retirement_contribution =
                excluded.monthly_retirement_contribution,
            primary_financial_concern = 
                excluded.primary_financial_concern,
            updated_at = CURRENT_TIMESTAMP
        """,
        (
            budgeting_experience,
            risk_tolerance,
            target_savings_rate,
            contributes_to_retirement,
            monthly_retirement_contribution,
            primary_financial_concern,
        ),
    )

    conn.commit()
    conn.close()

def complete_financial_profile():
    """Mark the financial profile as complete"""

    conn = get_db_connection()

    conn.execute(
        """
        UPDATE financial_profile
        SET profile_completed = 1,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = 1
        """
    )

    conn.commit()
    conn.close()

def get_financial_profile():
    """Return the user's saved financial profile"""

    conn = get_db_connection()

    profile = conn.execute(
        """
        SELECT
            employment_status,
            income_type,
            pay_frequency,
            expected_monthly_income,
            housing_type,
            primary_financial_goal,
            has_emergency_fund,
            emergency_fund_balance,
            budgeting_experience,
            risk_tolerance,
            target_savings_rate,
            contributes_to_retirement,
            monthly_retirement_contribution,
            primary_financial_concern,
            profile_completed
        FROM financial_profile
        WHERE id = 1
        """
    ).fetchone()

    conn.close()

    return profile
