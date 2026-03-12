from fastapi import APIRouter, Depends

from app.api.dependencies import get_orchestrator
from app.models.schemas import (
    BusinessIngestRequest,
    BusinessIngestResponse,
    BusinessQueryRequest,
    BusinessQueryResponse,
)
from app.services.orchestrator import AgentOrchestrator

router = APIRouter(prefix="/business", tags=["business"])


@router.post("/ingest", response_model=BusinessIngestResponse)
def business_ingest(
    payload: BusinessIngestRequest,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator),
) -> BusinessIngestResponse:
    return orchestrator.run_business_ingest_agent(payload)


@router.post("/query", response_model=BusinessQueryResponse)
def business_query(
    payload: BusinessQueryRequest,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator),
) -> BusinessQueryResponse:
    return orchestrator.run_business_query_agent(payload)
