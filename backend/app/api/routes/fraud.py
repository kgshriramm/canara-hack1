from fastapi import APIRouter, Depends

from app.api.dependencies import get_orchestrator
from app.models.schemas import FraudEvaluationResult, FraudSignalInput
from app.services.orchestrator import AgentOrchestrator

router = APIRouter(prefix="/fraud", tags=["fraud"])


@router.post("/evaluate", response_model=FraudEvaluationResult)
def fraud_evaluate(
    payload: FraudSignalInput,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator),
) -> FraudEvaluationResult:
    return orchestrator.run_fraud_agent(payload)
