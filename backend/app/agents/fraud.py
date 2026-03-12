from urllib.parse import urlparse

from app.models.schemas import FraudEvaluationResult, FraudSignalInput

RISK_WEIGHTS = {
    "is_new_merchant": 15,
    "high_amount": 20,
    "unusual_hour": 12,
    "suspicious_note": 10,
    "call_active": 30,
    "unknown_link": 18,
    "rapid_retries": 10,
    "high_value_personal": 12,
    "unknown_payee_type": 6,
    "merchant_verified_discount": -8,
}


def _status_for_score(score: int) -> str:
    if score <= 30:
        return "Safe"
    if score <= 60:
        return "Medium Risk"
    if score <= 80:
        return "High Risk"
    return "Fraud Likely"


def _recommended_action(status: str) -> str:
    actions = {
        "Safe": "Proceed with normal caution.",
        "Medium Risk": "Review merchant details and confirm intent before paying.",
        "High Risk": "Delay payment and verify via an independent trusted channel.",
        "Fraud Likely": "Block payment and report the attempt immediately.",
    }
    return actions[status]


def _is_unknown_domain(source_url: str | None, trusted_domains: list[str]) -> bool:
    if not source_url:
        return False

    parsed = urlparse(source_url)
    host = parsed.netloc.lower().strip()
    if not host:
        return True

    return host not in {d.lower() for d in trusted_domains}


def evaluate_fraud(signals: FraudSignalInput, trusted_domains: list[str]) -> FraudEvaluationResult:
    score = 0
    reasons: list[str] = []

    if signals.is_new_merchant:
        score += RISK_WEIGHTS["is_new_merchant"]
        reasons.append("New or unknown payee detected")

    if signals.high_amount_vs_user_baseline or signals.amount >= 50000:
        score += RISK_WEIGHTS["high_amount"]
        reasons.append("Transaction amount is high relative to expected behavior")

    if signals.unusual_hour:
        score += RISK_WEIGHTS["unusual_hour"]
        reasons.append("Payment initiated at an unusual time")

    if signals.suspicious_note:
        score += RISK_WEIGHTS["suspicious_note"]
        reasons.append("Payment note matches suspicious scam patterns")

    if signals.call_active:
        score += RISK_WEIGHTS["call_active"]
        reasons.append("Payment initiated during an active phone call")

    if signals.untrusted_source_link or _is_unknown_domain(signals.source_url, trusted_domains):
        score += RISK_WEIGHTS["unknown_link"]
        reasons.append("Payment opened from untrusted or unknown link source")

    if signals.rapid_retries or signals.repeated_attempts >= 3:
        score += RISK_WEIGHTS["rapid_retries"]
        reasons.append("Multiple repeated payment attempts detected")

    if signals.payee_type == "personal" and signals.amount >= 20000:
        score += RISK_WEIGHTS["high_value_personal"]
        reasons.append("High-value transfer to personal UPI ID")

    if signals.payee_type == "unknown":
        score += RISK_WEIGHTS["unknown_payee_type"]
        reasons.append("Payee type could not be confidently classified")

    if signals.merchant_verified:
        score += RISK_WEIGHTS["merchant_verified_discount"]
        reasons.append("Verified merchant profile reduced risk")

    score = max(0, min(score, 100))
    status = _status_for_score(score)

    if not reasons:
        reasons.append("No suspicious indicators detected")

    return FraudEvaluationResult(
        risk_score=score,
        status=status,
        reasons=reasons,
        recommended_action=_recommended_action(status),
    )
