from functools import lru_cache

from app.core.settings import get_settings
from app.services.orchestrator import AgentOrchestrator
from app.services.transactions import TransactionService


@lru_cache
def get_orchestrator() -> AgentOrchestrator:
    settings = get_settings()
    return AgentOrchestrator(trusted_domains=settings.trusted_payment_domains)


@lru_cache
def get_transaction_service() -> TransactionService:
    settings = get_settings()
    return TransactionService(
        trusted_domains=settings.trusted_payment_domains,
        verified_merchant_upi_ids=settings.verified_merchant_upi_ids,
        known_personal_upi_ids=settings.known_personal_upi_ids,
        suspicious_note_keywords=settings.suspicious_note_keywords,
    )
