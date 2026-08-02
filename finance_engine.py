from database import get_db_connection


class FinanceEngine:
    """Central place for budget calculations and financial summaries."""

    def get_month_summary(self, month):
        conn = get_db_connection()

        expected_income_row = conn.execute(
            "SELECT expected_income FROM income_settings WHERE month = ?", (month,)
        ).fetchone()
        expected_income = expected_income_row["expected_income"] if expected_income_row else 0

        totals = conn.execute(
            """
            SELECT type, COALESCE(SUM(amount), 0) AS total
            FROM transactions
            WHERE substr(transaction_date, 1, 7) = ?
            GROUP BY type
            """,
            (month,),
        ).fetchall()

        total_by_type = {row["type"]: row["total"] for row in totals}
        actual_income = total_by_type.get("income", 0)
        expenses = total_by_type.get("expense", 0)
        savings = total_by_type.get("savings", 0)
        investments = total_by_type.get("investment", 0)
        saved_invested = savings + investments
        income_for_rate = actual_income if actual_income > 0 else expected_income
        remaining = income_for_rate - expenses - saved_invested
        savings_rate = (saved_invested / income_for_rate * 100) if income_for_rate > 0 else 0

        recent_transactions = conn.execute(
            """
            SELECT t.*, c.name AS category_name
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE substr(t.transaction_date, 1, 7) = ?
            ORDER BY t.transaction_date DESC, t.id DESC
            LIMIT 8
            """,
            (month,),
        ).fetchall()

        spending_by_category = conn.execute(
            """
            SELECT COALESCE(c.name, 'Uncategorized') AS category_name,
                   COALESCE(SUM(t.amount), 0) AS total
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE substr(t.transaction_date, 1, 7) = ?
              AND t.type = 'expense'
            GROUP BY COALESCE(c.name, 'Uncategorized')
            ORDER BY total DESC
            """,
            (month,),
        ).fetchall()

        budget_usage = conn.execute(
            """
            SELECT c.name AS category_name,
                   c.monthly_budget,
                   COALESCE(SUM(t.amount), 0) AS actual
            FROM categories c
            LEFT JOIN transactions t
                ON c.id = t.category_id
                AND substr(t.transaction_date, 1, 7) = ?
            WHERE c.type = 'expense'
            GROUP BY c.id
            HAVING c.monthly_budget > 0 OR actual > 0
            ORDER BY actual DESC, c.name
            """,
            (month,),
        ).fetchall()

        conn.close()

        return {
            "month": month,
            "expected_income": expected_income,
            "actual_income": actual_income,
            "expenses": expenses,
            "savings": savings,
            "investments": investments,
            "saved_invested": saved_invested,
            "remaining": remaining,
            "savings_rate": savings_rate,
            "recent_transactions": recent_transactions,
            "spending_by_category": self._build_spending_rows(spending_by_category),
            "budget_usage": self._build_budget_usage_rows(budget_usage),
        }

    def get_budget_vs_actual(self, month):
        conn = get_db_connection()
        rows = conn.execute(
            """
            SELECT
                c.name,
                c.type,
                c.monthly_budget,
                COALESCE(SUM(t.amount), 0) AS actual,
                c.monthly_budget - COALESCE(SUM(t.amount), 0) AS difference
            FROM categories c
            LEFT JOIN transactions t
                ON c.id = t.category_id
                AND substr(t.transaction_date, 1, 7) = ?
            WHERE c.type IN ('expense', 'savings', 'investment')
            GROUP BY c.id
            ORDER BY c.type, c.name
            """,
            (month,),
        ).fetchall()
        conn.close()
        return rows

    @staticmethod
    def _build_budget_usage_rows(budget_usage):
        rows = []

        for row in budget_usage:
            monthly_budget = row["monthly_budget"] or 0
            actual = row["actual"] or 0

            percent_used = (
                actual / monthly_budget * 100
                if monthly_budget > 0
                else 0
            )

            remaining_amount = max(monthly_budget - actual, 0)
            over_amount = max(actual - monthly_budget, 0)

            rows.append({
                "category_name": row["category_name"],
                "monthly_budget": monthly_budget,
                "actual": actual,
                "percent_used": percent_used,
                "bar_width": min(percent_used, 100),
                "remaining_amount": remaining_amount,
                "over_amount": over_amount,
                "is_over_budget": actual > monthly_budget,
            })
        return rows

    @staticmethod
    def _build_spending_rows(spending_by_category):
        max_total = max([row["total"] for row in spending_by_category], default=0)
        rows = []
        for row in spending_by_category:
            total = row["total"] or 0
            rows.append({
                "category_name": row["category_name"],
                "total": total,
                "bar_width": (total / max_total * 100) if max_total > 0 else 0,
            })
        return rows
