from app.agents.business_rag import ingest_document, query_documents
from app.agents.finance import get_finance_advice
from app.agents.fraud import evaluate_fraud
from app.models.schemas import (
    BusinessIngestRequest,
    BusinessIngestResponse,
    BusinessQueryRequest,
    BusinessQueryResponse,
    FinanceAssistantRequest,
    FinanceAssistantResponse,
    FraudEvaluationResult,
    FraudSignalInput,
)


class AgentOrchestrator:
    def __init__(self, trusted_domains: list[str]):
        self.trusted_domains = trusted_domains

    def run_fraud_agent(self, payload: FraudSignalInput) -> FraudEvaluationResult:
        return evaluate_fraud(payload, trusted_domains=self.trusted_domains)

    def run_finance_agent(self, payload: FinanceAssistantRequest) -> FinanceAssistantResponse:
        return get_finance_advice(payload)

    def run_business_ingest_agent(self, payload: BusinessIngestRequest) -> BusinessIngestResponse:
        return ingest_document(payload)

    def run_business_query_agent(self, payload: BusinessQueryRequest) -> BusinessQueryResponse:
        return query_documents(payload)
