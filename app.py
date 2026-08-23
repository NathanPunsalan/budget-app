from datetime import date
import calendar

from flask import Flask, abort, redirect, render_template, request, url_for

from database import (
    complete_financial_profile,
    get_db_connection,
    get_financial_profile,
    init_db,
    save_financial_profile,
    save_financial_profile_step2,
    save_financial_profile_step3,
)

from finance_engine import FinanceEngine
from helpers import current_month, format_month, get_available_months

app = Flask(__name__)
finance_engine = FinanceEngine()


@app.template_filter("month_format")
def month_format(month):
    return format_month(month)


@app.context_processor
def inject_selected_month():
    return {"selected_month": request.args.get("month", current_month())}


@app.route("/")
def dashboard():
    month = request.args.get("month", current_month())
    summary = finance_engine.get_month_summary(month)
    return render_template(
        "dashboard.html",
        summary=summary,
        month=month,
        available_months=get_available_months(month),
    )


@app.route("/budget", methods=["GET", "POST"])
def budget():
    conn = get_db_connection()
    month = request.args.get("month", current_month())

    if request.method == "POST":
        form_type = request.form.get("form_type")

        if form_type == "income":
            expected_income = float(request.form.get("expected_income", 0) or 0)
            month_value = request.form.get("month", current_month())
            conn.execute(
                """
                INSERT INTO income_settings (month, expected_income)
                VALUES (?, ?)
                ON CONFLICT(month) DO UPDATE SET expected_income = excluded.expected_income
                """,
                (month_value, expected_income),
            )

        elif form_type == "category":
            name = request.form.get("name", "").strip()
            category_type = request.form.get("type")
            monthly_budget = float(request.form.get("monthly_budget", 0) or 0)
            if name:
                conn.execute(
                    """
                    INSERT INTO categories (name, type, monthly_budget)
                    VALUES (?, ?, ?)
                    ON CONFLICT(name) DO UPDATE SET
                        type = excluded.type,
                        monthly_budget = excluded.monthly_budget
                    """,
                    (name, category_type, monthly_budget),
                )

        conn.commit()
        conn.close()
        if form_type == "income":
            return redirect(url_for("budget", month=month_value))
        return redirect(url_for("budget", month=month))

    income_row = conn.execute(
        "SELECT expected_income FROM income_settings WHERE month = ?", (month,)
    ).fetchone()
    categories = conn.execute("SELECT * FROM categories ORDER BY type, name").fetchall()
    conn.close()

    expected_income = income_row["expected_income"] if income_row else 0
    return render_template(
        "budget.html",
        month=month,
        expected_income=expected_income,
        categories=categories,
    )


@app.route("/categories/<int:category_id>/edit", methods=["GET", "POST"])
def edit_category(category_id):
    month = request.args.get("month", current_month())
    conn = get_db_connection()

    category = conn.execute("SELECT * FROM categories WHERE id = ?", (category_id,)).fetchone()

    if category is None:
        conn.close()
        abort(404)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        category_type = request.form.get("type")
        monthly_budget = float(request.form.get("monthly_budget", 0) or 0)

        if name:
            conn.execute(
                """
                UPDATE categories
                SET name = ?,
                    type = ?,
                    monthly_budget = ?
                WHERE id = ?
                """,
                (name, category_type, monthly_budget, category_id),
            )
            conn.commit()

        conn.close()
        return redirect(url_for("budget", month=month))

    conn.close()
    return render_template("edit_category.html", category=category, month=month)


@app.route("/categories/<int:category_id>/delete", methods=["POST"])
def delete_category(category_id):
    month = request.args.get("month", current_month())
    conn = get_db_connection()

    conn.execute("UPDATE transactions SET category_id = NULL WHERE category_id = ?", (category_id,))
    conn.execute("UPDATE recurring_transactions SET category_id = NULL WHERE category_id = ?", (category_id,))
    conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))

    conn.commit()
    conn.close()
    return redirect(url_for("budget", month=month))


@app.route("/transactions", methods=["GET", "POST"])
def transactions():
    conn = get_db_connection()
    month = request.args.get("month", current_month())

    if request.method == "POST":
        transaction_date = request.form.get("transaction_date") or date.today().isoformat()
        description = request.form.get("description", "").strip()
        category_id = request.form.get("category_id") or None
        transaction_type = request.form.get("type", "").strip()
        notes = request.form.get("notes", "").strip()

        valid_transaction_types = {
            "income",
            "expense",
            "savings",
            "investment",
        }

        try:
            amount = float(request.form.get("amount", 0) or 0)

        except ValueError:
            amount = 0

        error = None

        if not description:
            error = "Please enter a transaction description."

        elif transaction_type not in valid_transaction_types:
            error = "Please select a valid transaction type."

        elif amount <= 0:
            error = "Transaction amount must be greater than zero."

        elif category_id is not None:
            category = conn.execute(
                """
                SELECT id, type
                FROM categories
                WHERE id = ?
                """,
                (category_id,),
            ).fetchone()

            if category is None:
                error = "Please select a valid category."

            elif category["type"] != transaction_type:
                error = (
                    "The selected category does not match "
                    "the transaction type."
                )

        if error is None:
            conn.execute(
                """
                INSERT INTO transactions
                    (transaction_date, description, category_id, type, amount, notes)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    transaction_date,
                    description,
                    category_id,
                    transaction_type,
                    amount,
                    notes,
                ),
            )

            conn.commit()
            conn.close()

            return redirect(
                url_for(
                    "transactions",
                    month=transaction_date[:7],
                )
            )

        categories = conn.execute(
            "SELECT * FROM categories ORDER BY type, name"
        ).fetchall()

        transaction_rows = conn.execute(
            """
            SELECT t.*, c.name AS category_name
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE substr(t.transaction_date, 1, 7) = ?
            ORDER BY t.transaction_date DESC, t.id DESC
            """,
            (month,),
        ).fetchall()

        conn.close()

        form_data = {
            "transaction_date": transaction_date,
            "description": description,
            "category_id": category_id,
            "type": transaction_type,
            "amount": request.form.get("amount", ""),
            "notes": notes,
        }

        return render_template(
            "transactions.html",
            categories=categories,
            transactions=transaction_rows,
            today=transaction_date,
            month=month,
            available_months=get_available_months(month),
            error=error,
            form_data=form_data,
        )

    categories = conn.execute("SELECT * FROM categories ORDER BY type, name").fetchall()
    transaction_rows = conn.execute(
        """
        SELECT t.*, c.name AS category_name
        FROM transactions t
        LEFT JOIN categories c ON t.category_id = c.id
        WHERE substr(t.transaction_date, 1, 7) = ?
        ORDER BY t.transaction_date DESC, t.id DESC
        """,
        (month,),
    ).fetchall()
    conn.close()

    return render_template(
        "transactions.html",
        categories=categories,
        transactions=transaction_rows,
        today=date.today().isoformat() if month == current_month() else f"{month}-01",
        month=month,
        available_months=get_available_months(month),
    )


@app.route("/transactions/<int:transaction_id>/edit", methods=["GET", "POST"])
def edit_transaction(transaction_id):
    conn = get_db_connection()

    transaction = conn.execute("SELECT * FROM transactions WHERE id = ?", (transaction_id,)).fetchone()

    if transaction is None:
        conn.close()
        abort(404)

    if request.method == "POST":
        transaction_date = request.form.get("transaction_date") or date.today().isoformat()
        description = request.form.get("description", "").strip()
        category_id = request.form.get("category_id") or None

        transaction_type = request.form.get("type", "").strip()
        notes = request.form.get("notes", "").strip()

        valid_transaction_types = {
            "income",
            "expense",
            "savings",
            "investment",
        }

        try:
            amount = float(request.form.get("amount", 0) or 0)

        except ValueError:
            amount = 0

        error = None

        if not description:
            error = "Please enter a transaction description."

        elif transaction_type not in valid_transaction_types:
            error = "Please select a valid transaction type."

        elif amount <= 0:
            error = "Transaction amount must be greater than zero."

        elif category_id is not None:
            category = conn.execute(
                """
                SELECT id, type
                FROM categories
                WHERE id = ?
                """,
                (category_id,),
            ).fetchone()

            if category is None:
                error = "Please select a valid category."

            elif category["type"] != transaction_type:
                error = (
                    "The selected category does not match "
                    "the transaction type."
                )

        if error is None:
            conn.execute(
                """
                UPDATE transactions
                SET transaction_date = ?,
                    description = ?,
                    category_id = ?,
                    type = ?,
                    amount = ?,
                    notes = ?
                WHERE id = ?
                """,
                (
                    transaction_date,
                    description,
                    category_id,
                    transaction_type,
                    amount,
                    notes,
                    transaction_id,
                ),
            )

            conn.commit()
            conn.close()

            return redirect(
                url_for(
                    "transactions",
                    month=transaction_date[:7]
                )
            )

        form_data = {
            "transaction_date": transaction_date,
            "description": description,
            "category_id": category_id,
            "type": transaction_type,
            "amount": request.form.get("amount", ""),
            "notes": notes,
        }

        categories = conn.execute(
            "SELECT * FROM categories ORDER BY type, name"
        ).fetchall()

        conn.close()

        return render_template(
            "edit_transaction.html",
            transaction=transaction,
            categories=categories,
            month=transaction_date[:7],
            error=error,
            form_data=form_data,
        )

    categories = conn.execute("SELECT * FROM categories ORDER BY type, name").fetchall()
    conn.close()

    return render_template(
        "edit_transaction.html",
        transaction=transaction,
        categories=categories,
        month=transaction["transaction_date"][:7],
    )


@app.route("/transactions/<int:transaction_id>/delete", methods=["POST"])
def delete_transaction(transaction_id):
    conn = get_db_connection()
    transaction = conn.execute(
        "SELECT transaction_date FROM transactions WHERE id = ?", (transaction_id,)
    ).fetchone()
    month = transaction["transaction_date"][:7] if transaction else current_month()
    conn.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("transactions", month=month))


@app.route("/recurring", methods=["GET", "POST"])
def recurring():
    conn = get_db_connection()
    month = request.args.get("month", current_month())

    if request.method == "POST":
        description = request.form.get("description", "").strip()
        category_id = request.form.get("category_id") or None
        transaction_type = request.form.get("type")
        amount = float(request.form.get("amount", 0) or 0)
        day_of_month = int(request.form.get("day_of_month", 1) or 1)
        notes = request.form.get("notes", "").strip()

        day_of_month = max(1, min(day_of_month, 31))

        if description and amount > 0:
            conn.execute(
                """
                INSERT INTO recurring_transactions
                    (description, category_id, type, amount, day_of_month, notes, active)
                VALUES (?, ?, ?, ?, ?, ?, 1)
                """,
                (description, category_id, transaction_type, amount, day_of_month, notes),
            )
            conn.commit()

        conn.close()
        return redirect(url_for("recurring", month=month))

    categories = conn.execute("SELECT * FROM categories ORDER BY type, name").fetchall()
    recurring_rows = conn.execute(
        """
        SELECT r.*, c.name AS category_name
        FROM recurring_transactions r
        LEFT JOIN categories c ON r.category_id = c.id
        ORDER BY r.type, r.day_of_month, r.description
        """
    ).fetchall()
    conn.close()

    return render_template(
        "recurring.html",
        categories=categories,
        recurring_transactions=recurring_rows,
        month=month,
        available_months=get_available_months(month),
    )


@app.route("/recurring/generate", methods=["POST"])
def generate_recurring():
    month = request.form.get("month", current_month())
    year, month_number = [int(part) for part in month.split("-")]
    last_day = calendar.monthrange(year, month_number)[1]

    conn = get_db_connection()
    recurring_rows = conn.execute(
        "SELECT * FROM recurring_transactions WHERE active = 1 ORDER BY day_of_month, description"
    ).fetchall()

    for row in recurring_rows:
        transaction_day = min(row["day_of_month"], last_day)
        transaction_date = f"{month}-{transaction_day:02d}"

        existing = conn.execute(
            """
            SELECT id FROM transactions
            WHERE substr(transaction_date, 1, 7) = ?
              AND generated_from_recurring_id = ?
            """,
            (month, row["id"]),
        ).fetchone()

        if existing:
            continue

        conn.execute(
            """
            INSERT INTO transactions
                (transaction_date, description, category_id, type, amount, notes, generated_from_recurring_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (transaction_date, row["description"], row["category_id"], row["type"], row["amount"], row["notes"], row["id"]),
        )

    conn.commit()
    conn.close()
    return redirect(url_for("transactions", month=month))


@app.route("/recurring/<int:recurring_id>/delete", methods=["POST"])
def delete_recurring(recurring_id):
    month = request.args.get("month", current_month())
    conn = get_db_connection()
    conn.execute("DELETE FROM recurring_transactions WHERE id = ?", (recurring_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("recurring", month=month))


@app.route("/reports")
def reports():
    month = request.args.get("month", current_month())
    summary = finance_engine.get_month_summary(month)
    budget_vs_actual = finance_engine.get_budget_vs_actual(month)
    return render_template(
        "reports.html",
        month=month,
        summary=summary,
        budget_vs_actual=budget_vs_actual,
        available_months=get_available_months(month),
    )

@app.route("/financial-profile", methods=["GET", "POST"])
def financial_profile():
    if request.method == "POST":
        employment_status = request.form.get("employment_status", "").strip()
        income_type = request.form.get("income_type", "").strip()
        pay_frequency = request.form.get("pay_frequency", "").strip()

        valid_employment_statuses = {
            "full_time",
            "part_time",
            "student",
            "student_employed",
            "self_employed",
            "unemployed",
            "retired",
        }

        valid_income_types = {
            "fixed",
            "variable",
            "mixed",
        }

        valid_pay_frequencies = {
            "weekly",
            "biweekly",
            "twice_monthly",
            "monthly",
            "other"
        }

        if (
            employment_status not in valid_employment_statuses
            or income_type not in valid_income_types
            or pay_frequency not in valid_pay_frequencies
        ):
            return render_template(
                "financial_profile.html",
                error="Please select a valid option for every question."
            )

        save_financial_profile(
            employment_status,
            income_type,
            pay_frequency,
        )
    
        return redirect(url_for("financial_profile_step2"))
    
    profile = get_financial_profile()

    return render_template(
        "financial_profile.html",
        profile=profile,
        )

@app.route("/financial-profile/step-2", methods=["GET", "POST"])
def financial_profile_step2():
    if request.method == "POST":
        expected_monthly_income = request.form.get(
            "expected_monthly_income",
            ""
        ).strip()

        housing_type = request.form.get(
            "housing_type",
            ""
        ).strip()

        primary_financial_goal = request.form.get(
            "primary_financial_goal",
            ""
        ).strip()

        has_emergency_fund = (
            request.form.get("has_emergency_fund")  == "yes"
        )

        emergency_fund_balance = request.form.get(
            "emergency_fund_balance",
            ""
        ).strip()

        valid_housing_types = {
            "rent",
            "own",
            "family",
            "military_housing",
            "other",
        }

        valid_financial_goals = {
            "emergency_fund",
            "pay_off_debt",
            "save_for_house",
            "retirement",
            "increase_investments",
            "general_budgeting",
            "other",
        }

        if housing_type not in valid_housing_types:
            return render_template(
                "financial_profile_step2.html",
                profile=get_financial_profile(),
                error="Please select a valid housing type."
            )

        if primary_financial_goal not in valid_financial_goals:
            return render_template(
                "financial_profile_step2.html",
                profile=get_financial_profile(),
                error="Please select a valid financial goal."
            )

        try:
            expected_monthly_income = float(expected_monthly_income)

            if expected_monthly_income < 0:
                raise ValueError

        except ValueError:
            return render_template(
                "financial_profile_step2.html",
                profile=get_financial_profile(),
                error="Expected monthly income must be a valid non-negative amount."
            )

        if has_emergency_fund:
            try:
                emergency_fund_balance = float(emergency_fund_balance)

                if emergency_fund_balance < 0:
                    raise ValueError

            except ValueError:
                return render_template(
                    "financial_profile_step2.html",
                    profile=get_financial_profile(),
                    error="Emergency fund balance must be a non-negative amount."
                )
        else:
            emergency_fund_balance = 0

        save_financial_profile_step2(
            expected_monthly_income,
            housing_type,
            primary_financial_goal,
            int(has_emergency_fund),
            emergency_fund_balance,
        )

        return redirect(url_for("financial_profile_step3"))

    profile = get_financial_profile()

    return render_template(
        "financial_profile_step2.html",
        profile=profile,
    )

@app.route("/financial-profile/step-3", methods=["GET", "POST"])
def financial_profile_step3():
    if request.method == "POST":
        budgeting_experience = request.form.get(
            "budgeting_experience",
            "",
        ).strip()

        risk_tolerance = request.form.get(
            "risk_tolerance",
            "",
        ).strip()

        target_savings_rate = request.form.get(
            "target_savings_rate",
            "",
        ).strip()

        contributes_to_retirement = (
            request.form.get("contributes_to_retirement") == "yes"
        )

        monthly_retirement_contribution = request.form.get(
            "monthly_retirement_contribution",
            "",
        ).strip()

        primary_financial_concern = request.form.get(
            "primary_financial_concern",
            "",
        ).strip()

        valid_budgeting_experiences = {
            "beginner",
            "intermediate",
            "advanced",
        }

        valid_risk_tolerances = {
            "conservative",
            "moderate",
            "aggressive",
        }

        valid_financial_concerns = {
            "spending_too_much",
            "paying_off_debt",
            "building_savings",
            "investing",
            "retirement",
            "irregular_income",
            "other",
        }

        if budgeting_experience not in valid_budgeting_experiences:
            return render_template(
                "financial_profile_step3.html",
                profile=get_financial_profile(),
                error="Please select your budgeting experience."
            )

        if risk_tolerance not in valid_risk_tolerances:
            return render_template(
                "financial_profile_step3.html",
                profile=get_financial_profile(),
                error="Please select a valid risk tolerance."
            )

        if primary_financial_concern not in valid_financial_concerns:
            return render_template(
                "financial_profile_step3.html",
                profile=get_financial_profile(),
                error="Please select your primary financial concern.",
            )

        try:
            target_savings_rate = float(target_savings_rate)

            if not 0 <= target_savings_rate <= 100:
                raise ValueError

        except ValueError:
            return render_template(
                "financial_profile_step3.html",
                profile=get_financial_profile(),
                error="Target savings rate must be between 0 and 100.",
            )

        if contributes_to_retirement:
            try:
                monthly_retirement_contribution = float(
                    monthly_retirement_contribution
                )

                if monthly_retirement_contribution < 0:
                    raise ValueError

            except ValueError:
                return render_template(
                    "financial_profile_step3.html",
                    profile=get_financial_profile(),
                    error=(
                        "Monthly retirement contribution must be "
                        "a valid non-negative amount."
                    ),
                )

        else:
            monthly_retirement_contribution = 0

        save_financial_profile_step3(
            budgeting_experience,
            risk_tolerance,
            target_savings_rate,
            int(contributes_to_retirement),
            monthly_retirement_contribution,
            primary_financial_concern,
        )

        return redirect(url_for("financial_profile_step4"))

    profile = get_financial_profile()

    return render_template(
        "financial_profile_step3.html",
        profile=profile,
    )

@app.route("/financial-profile/step-4", methods=["GET", "POST"])
def financial_profile_step4():
    profile = get_financial_profile()

    if profile is None:
        return redirect(url_for("financial_profile"))

    required_fields = [
        "employment_status",
        "income_type",
        "pay_frequency",
        "expected_monthly_income",
        "housing_type",
        "primary_financial_goal",
        "has_emergency_fund",
        "budgeting_experience",
        "risk_tolerance",
        "target_savings_rate",
        "contributes_to_retirement",
        "primary_financial_concern",
    ]

    missing_fields = [
        field_name
        for field_name in required_fields
        if profile[field_name] is None
    ]

    if missing_fields:
        return render_template(
            "financial_profile_step4.html",
            profile=profile,
            error=(
                "Your profile is incomplete. Please return to the previous "
                "steps and complete all required fields."
            ),
        )

    if request.method == "POST":
        complete_financial_profile()
        return redirect(url_for("financial_profile_complete"))

    return render_template(
        "financial_profile_step4.html",
        profile=profile,
    )

@app.route("/financial-profile/complete")
def financial_profile_complete():
    profile = get_financial_profile()

    if profile is None or profile["profile_completed"] != 1:
        return redirect(url_for("financial_profile"))

    return render_template(
        "financial_profile_complete.html",
        profile=profile
    )

if __name__ == "__main__":
    init_db()

    app.run(debug=True)
