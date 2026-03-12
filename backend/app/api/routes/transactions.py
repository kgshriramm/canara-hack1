from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import get_transaction_service
from app.models.schemas import (
    TransactionConfirmRequest,
    TransactionCreateRequest,
    TransactionCreateResponse,
    TransactionStatusResponse,
    UPIScanRequest,
    UPIScanResponse,
)
from app.services.transactions import TransactionService

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.post("/scan", response_model=UPIScanResponse)
def scan_upi(
    payload: UPIScanRequest,
    service: TransactionService = Depends(get_transaction_service),
) -> UPIScanResponse:
    return service.scan_upi_request(payload)


@router.post("", response_model=TransactionCreateResponse)
def create_transaction(
    payload: TransactionCreateRequest,
    service: TransactionService = Depends(get_transaction_service),
) -> TransactionCreateResponse:
    try:
        return service.create_transaction(payload)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{transaction_id}/confirm", response_model=TransactionStatusResponse)
def confirm_transaction(
    transaction_id: str,
    payload: TransactionConfirmRequest,
    service: TransactionService = Depends(get_transaction_service),
) -> TransactionStatusResponse:
    try:
        return service.confirm_transaction(transaction_id=transaction_id, user_id=payload.user_id)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/{transaction_id}", response_model=TransactionStatusResponse)
def get_transaction(
    transaction_id: str,
    service: TransactionService = Depends(get_transaction_service),
) -> TransactionStatusResponse:
    try:
        return service.get_transaction(transaction_id)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
