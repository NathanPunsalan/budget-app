class FinancialHealthEngine:
    """Calculates a user's monthly financial health assessment."""

    CASH_FLOW_MAX_SCORE = 40
    BUDGET_DISCIPLINE_MAX_SCORE = 35
    INCOME_STABILITY_MAX_SCORE = 25

    def calculate_assessment(self, financial_data):
        cash_flow = self.calculate_cash_flow_score(financial_data)
        budget_discipline = self.calculate_budget_discipline_score(financial_data)
        income_stability = self.calculate_income_stability_score(financial_data)

        categories = {
            "cash_flow": cash_flow,
            "budget_discipline": budget_discipline,
            "income_stability": income_stability
        }

        available_categories = {
            name: category
            for name, category in categories.items()
            if category["status"] == "available"
        }

        points_earned = sum(
            category["score"]
            for category in available_categories.values()
        )

        points_available = sum(
            category["max_score"]
            for category in available_categories.values()
        )

        if points_available > 0:
            overall_score = round(
                (points_earned / points_available) * 100
        )
        else:
            overall_score = 0

        missing_categories = self.get_missing_categories(categories)

        available_category_count = len(available_categories)
        total_category_count = len(categories)

        is_provisional = (
            available_category_count < total_category_count
        )

        return {
            "overall_score": overall_score,
            "label": self.get_score_label(overall_score),
            "is_provisional": is_provisional,
            "available_categories": available_category_count,
            "total_categories": total_category_count,
            "missing_categories": missing_categories,
            "categories": categories
        }

    def calculate_cash_flow_score(self, financial_data):
        actual_income = financial_data.get("actual_income")
        actual_expense = financial_data.get("actual_expense")

        if actual_income is None or actual_expense is None:
            return {
                "score": 0,
                "max_score": self.CASH_FLOW_MAX_SCORE,
                "status": "unavailable",
                "message": "Income and expense data are required.",
                "net_cash_flow": None,
                "cash_flow_margin": None
            }

        if actual_income <= 0:
            return {
                "score": 0,
                "max_score": self.CASH_FLOW_MAX_SCORE,
                "status": "unavailable",
                "message": "Positive income is required to calculate cash flow.",
                "net_cash_flow": actual_income - actual_expense,
                "cash_flow_margin": None
            }

        net_cash_flow = actual_income - actual_expense
        cash_flow_margin = net_cash_flow / actual_income

        if cash_flow_margin >= 0.20:
            score = 40
            message = "Excellent cash flow with at least 20% of income remaining."

        elif cash_flow_margin >= 0.15:
            score = 36
            message = "Strong cash flow with at least 15% of income remaining."

        elif cash_flow_margin >= 0.10:
            score = 32
            message = "Healthy cash flow with at least 10% of income remaining."

        elif cash_flow_margin >= 0.05:
            score = 26
            message = "Positive cash flow, but there is limited financial margin."

        elif cash_flow_margin >= 0:
            score = 18
            message = "Income currently covers expenses with little money remaining."

        elif cash_flow_margin >= -0.05:
            score = 12
            message = "Expenses are slightly higher than income."

        elif cash_flow_margin >= -0.10:
            score = 8
            message = "Expenses are moderately higher than income."

        else:
            score = 0
            message = "Expenses significantly exceed income."

        return {
            "score" : score,
            "max_score": self.CASH_FLOW_MAX_SCORE,
            "status": "available",
            "message": message,
            "net_cash_flow": round(net_cash_flow, 2),
            "cash_flow_margin": round(cash_flow_margin, 4)
        }
        

    def calculate_budget_discipline_score(self, financial_data):
        budgeted_expense = financial_data.get("budgeted_expense")
        actual_expense = financial_data.get("actual_expense")

        if budgeted_expense is None or actual_expense is None:
            return {
                "score": 0,
                "max_score": self.BUDGET_DISCIPLINE_MAX_SCORE,
                "status": "unavailable",
                "message": "Budgeted and actual expense data are required.",
                "budget_variance": None,
                "budget_variance_percent": None
            }

        if budgeted_expense <= 0:
            return {
                "score": 0,
                "max_score": self.BUDGET_DISCIPLINE_MAX_SCORE,
                "status": "unavailable",
                "message": "A positive expense budget is required.",
                "budget_variance": actual_expense - budgeted_expense,
                "budget_variance_percent": None
            }

        budget_variance = actual_expense - budgeted_expense
        budget_variance_percent = budget_variance / budgeted_expense

        if budget_variance_percent <= 0:
            score = max
            message = "Excellent budget discipline. Spending stayed within budget."

        elif budget_variance_percent <= 0.05:
            score = 30
            message = "Strong budget discipline. Spending was slightly over budget."

        elif budget_variance_percent <= 0.10:
            score = 25
            message = "Good budget discipline, but spending exceed the budget."

        elif budget_variance_percent <= 0.20:
            score = 18
            message = "Budget discipline needs attention. Spending was moderately over budget."

        elif budget_variance_percent <= 0.30:
            score = 10
            message = "Spending was significantly over budget."

        else:
            score = 0
            message = "Spending greatly exceeded the planned budget."

        return {
            "score": score,
            "max_score": self.BUDGET_DISCIPLINE_MAX_SCORE,
            "status": "available",
            "message": message,
            "budget_variance": round(budget_variance, 2),
            "budget_variance_percent": round(budget_variance_percent, 4)
        }

    def calculate_income_stability_score(self, financial_data):
        employment_status = financial_data.get("employment_data")
        income_type = financial_data.get("income_type")
        pay_frequency = financial_data.get("pay_frequency")

        if (
            employment_status is None
            or income_type is None
            or pay_frequency is None
        ):
            return {
                "score": 0,
                "max_score": self.INCOME_STABILITY_MAX_SCORE,
                "status": "unavailable",
                "message": "Employment and income profile data are required.",
                "employment_status": employment_status,
                "income_type": income_type,
                "pay_frequency": pay_frequency
            }

        employment_status = employment_status.strip().lower()
        income_type = income_type.strip().lower()
        pay_frequency = pay_frequency.strip().lower()

        score = 0

        # Employment status: maximum 10 points
        # Version 1 uses employment and income categories as a basic estimate
        # of income predictability.
        #
        # TODO: Replace or supplement these fixed scores with an algorithm that
        # analyzes actual income history. Self-employed, commission-based, gig,
        # and irregular earners should be eligible for the maximum score when
        # their income is consistent, sufficient, and supported by strong reserves.
        employment_scores = {
            "full-time": 10,
            "part-time": 7,
            "self-employed": 6,
            "student": 4,
            "retired": 8,
            "unemployed": 0
        }

        # TODO: Variable income should not automatically mean unstable income.
        # Future scoring should consider average earnings, month-to-month variance,
        # income trend, length of income history, and emergency savings.
        # Income type: maximum 10 points
        income_type_scores = {
            "salary": 10,
            "hourly": 8,
            "commission": 6,
            "self-employed": 6,
            "gig income": 4,
            "benefits": 7,
            "retirement income": 8,
            "other": 5
        }

        score += income_type_scores.get(income_type, 5)

        # Pay frequency: maximum 5 points
        # TODO: Irregular pay frequency may still receive full points when historical
        # income is reliable and the user maintains enough cash reserves to handle
        # uneven payment timing.
        pay_frequency_scores = {
            "weekly": 4,
            "biweekly": 5,
            "semi-monthly": 5,
            "monthly": 4,
            "irregular": 1
        }
        # TODO: Replace fixed variable-income penalties with historical analysis.
        # Future scoring should compare the current month's income amount and
        # payment frequency against the user's normal range. For example, if a
        # self-employed user normally receives 4-6 payments per month but only
        # receives 1-2, stability points may be deducted. Deposit count should
        # be evaluated alongside total income because fewer, larger payments
        # may still represent stable earnings.

        score += pay_frequency_scores.get(pay_frequency, 2)

        score = min(score, self.INCOME_STABILITY_MAX_SCORE)

        if score >= 22:
            message = "Income appears highly stable and predictable."

        elif score >= 18:
            message = "Income appears generally stable with some potential variation."

        elif score >= 13:
            message = "Income stability is moderate and may vary between pay periods."

        elif score >= 7:
            message = "Income may be inconsistent or difficult to predict."

        else:
            message = "Income currently appears highly unstable or unavailable."

        return {
            "score": score,
            "max_score": self.INCOME_STABILITY_MAX_SCORE,
            "status": "available",
            "message": message,
            "employment_status": employment_status,
            "income_type": income_type,
            "pay_frequency": pay_frequency
        }

    def get_missing_categories(self, categories):
        category_names = {
            "cash_flow": "Cash Flow",
            "budget_discipline": "Budget Discipline",
            "income_stability": "Income Stability"
        }

        return [
            category_names.get(name, name.replace("_", " ").title())
            for name, category in categories.items()
            if category["status"] != "available"
        ]

    def get_score_label(self, score):
        if score is None:
            return "Not Available"

        if score >= 85:
            return "Excellent"

        if score >= 70:
            return "Good"

        if score >= 55:
            return "Fair"

        if score >= 40:
            return "Needs Attention"

        return "At Risk"