from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

PayeeType = Literal["merchant", "personal", "unknown"]
RiskAction = Literal["allow", "step_up", "hold", "block"]
TransactionState = Literal[
    "initiated",
    "scanned",
    "parsed",
    "risk_checked",
    "allowed",
    "step_up_required",
    "on_hold",
    "blocked",
    "settled",
    "failed",
]


class FraudSignalInput(BaseModel):
    user_id: str
    merchant_name: str
    amount: float = Field(gt=0)
    timestamp: datetime
    is_new_merchant: bool = False
    high_amount_vs_user_baseline: bool = False
    unusual_hour: bool = False
    suspicious_note: bool = False
    call_active: bool = False
    source_url: str | None = None
    untrusted_source_link: bool = False
    repeated_attempts: int = 0
    rapid_retries: bool = False
    payee_type: PayeeType = "unknown"
    merchant_verified: bool = False


class FraudEvaluationResult(BaseModel):
    risk_score: int = Field(ge=0, le=100)
    status: str
    reasons: list[str]
    recommended_action: str


class FinanceAssistantRequest(BaseModel):
    user_id: str
    monthly_income: float = Field(gt=0)
    monthly_expenses: float = Field(ge=0)
    query: str


class FinanceAssistantResponse(BaseModel):
    response: str


class BusinessIngestRequest(BaseModel):
    business_id: str
    document_id: str
    content: str


class BusinessIngestResponse(BaseModel):
    status: str
    chunks_indexed: int


class BusinessQueryRequest(BaseModel):
    business_id: str
    question: str


class BusinessQueryResponse(BaseModel):
    answer: str
    supporting_chunks: list[str]


class UPIScanRequest(BaseModel):
    scan_payload: str
    source_url: str | None = None


class UPIScanPayee(BaseModel):
    upi_id: str
    name: str | None = None
    payee_type: PayeeType
    is_merchant: bool
    merchant_code: str | None = None


class UPIScanResponse(BaseModel):
    is_valid: bool
    payee: UPIScanPayee | None = None
    amount: float | None = None
    note: str | None = None
    source_url: str | None = None
    raw_params: dict[str, str] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)


class TransactionRiskFeatures(BaseModel):
    new_payee: bool
    high_amount_vs_user_baseline: bool
    unusual_time: bool
    suspicious_note: bool
    call_active: bool
    untrusted_source_link: bool
    rapid_retries: bool
    payee_type: PayeeType


class TransactionCreateRequest(BaseModel):
    user_id: str
    payer_upi_id: str
    payee_upi_id: str | None = None
    amount: float | None = Field(default=None, gt=0)
    note: str | None = None
    payee_name: str | None = None
    merchant_code: str | None = None
    payee_type_hint: PayeeType | None = None
    scan_payload: str | None = None
    source_url: str | None = None
    call_active: bool = False
    unusual_hour: bool | None = None
    idempotency_key: str
    initiated_at: datetime = Field(default_factory=datetime.utcnow)


class TransactionDecision(BaseModel):
    risk_score: int = Field(ge=0, le=100)
    risk_status: str
    action: RiskAction
    reasons: list[str]
    recommended_action: str


class TransactionCreateResponse(BaseModel):
    transaction_id: str
    state: TransactionState
    decision: TransactionDecision
    risk_features: TransactionRiskFeatures
    payee_type: PayeeType
    is_merchant: bool
    requires_step_up: bool


class TransactionConfirmRequest(BaseModel):
    user_id: str


class TransactionStatusResponse(BaseModel):
    transaction_id: str
    user_id: str
    state: TransactionState
    amount: float
    payer_upi_id: str
    payee_upi_id: str
    payee_type: PayeeType
    is_merchant: bool
    decision: TransactionDecision
    risk_features: TransactionRiskFeatures
    updated_at: datetime
