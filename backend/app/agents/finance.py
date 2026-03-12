from app.models.schemas import FinanceAssistantRequest, FinanceAssistantResponse


def get_finance_advice(payload: FinanceAssistantRequest) -> FinanceAssistantResponse:
    disposable = payload.monthly_income - payload.monthly_expenses
    savings_ratio = (disposable / payload.monthly_income) if payload.monthly_income else 0

    if savings_ratio >= 0.3:
        base = (
            "Strong savings position. Consider diversifying across emergency fund, "
            "index funds, and retirement accounts."
        )
    elif savings_ratio >= 0.1:
        base = "Moderate savings. Improve consistency with automatic transfers and monthly spend caps."
    else:
        base = (
            "Low savings margin. Prioritize expense cuts, debt repayment, and emergency reserve "
            "before investing aggressively."
        )

    response = (
        f"Query: {payload.query}. "
        f"Estimated disposable income is {disposable:.2f} per month. "
        f"{base} "
        "This is educational guidance, not regulated financial advice."
    )

    return FinanceAssistantResponse(response=response)
