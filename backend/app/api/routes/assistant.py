from fastapi import APIRouter, Depends

from app.api.dependencies import get_orchestrator
from app.models.schemas import FinanceAssistantRequest, FinanceAssistantResponse
from app.services.orchestrator import AgentOrchestrator

router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.post("/finance", response_model=FinanceAssistantResponse)
def finance_assistant(
    payload: FinanceAssistantRequest,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator),
) -> FinanceAssistantResponse:
    return orchestrator.run_finance_agent(payload)
