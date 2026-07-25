class FinancialHealthEngine:
    """Calculates a user's monthly financial health assessment."""

    CASH_FLOW_MAX_SCORE = 40
    BUDGET_DISCIPLINE_MAX_SCORE = 35
    INCOME_STABILITY_MAX_SCORE = 25

    def calculate_assessment(self, financial_data):
        """
        Calculate the complete financial health assessment.

        Args:
            financial_data: Dictionary containing the financial values
                required by the scoring categories.

        Returns:
            Dictionary containing the overall score, label,
            provisional status, and category results.
        """

        cash_flow = self.calculate_cash_flow_score(financial_data)
        budget_discipline = self.calculate_budget_discipline_score(
            financial_data
        )
        income_stability = self.calculate_income_stability_score(
            financial_data
        )

        categories = {
            "cash_flow": cash_flow,
            "budget_discipline": budget_discipline,
            "income_stability": income_stability,
        }

        available_categories = [
            category
            for category in categories.values()
            if category["status"] != "unavailable"
        ]

        points_earned = sum(
            category["score"]
            for category in available_categories
        )

        points_available = sum(
            category["max_score"]
            for category in available_categories
        )

        if points_available == 0:
            overall_score = None
        else:
            overall_score = round(
                (points_earned / points_available) * 100
            )

        return {
            "overall_score": overall_score,
            "label": self.get_score_label(overall_score),
            "is_provisional": any(
                category["status"] == "provisional"
                for category in categories.values()
            ),
            "categories": categories,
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
        pass

    def calculate_income_stability_score(self, financial_data):
        pass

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