from datetime import date, datetime
from database import get_db_connection


def current_month():
    """Return the current month in database-friendly YYYY-MM format."""
    return date.today().strftime("%Y-%m")


def format_month(month):
    """Convert YYYY-MM into a readable month label, such as Jul 2026."""
    return datetime.strptime(month, "%Y-%m").strftime("%b %Y")


def get_available_months(selected_month=None):
    """Return months that have budget data, transaction data, or the current month."""
    conn = get_db_connection()
    rows = conn.execute(
        """
        SELECT month FROM income_settings
        UNION
        SELECT substr(transaction_date, 1, 7) AS month FROM transactions
        UNION
        SELECT ? AS month
        ORDER BY month DESC
        """,
        (current_month(),),
    ).fetchall()
    conn.close()

    months = [row["month"] for row in rows]
    if selected_month and selected_month not in months:
        months.append(selected_month)
        months.sort(reverse=True)
    return months
