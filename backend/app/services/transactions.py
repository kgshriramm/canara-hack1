from __future__ import annotations

from datetime import UTC, datetime, timedelta
from statistics import median
from urllib.parse import urlparse
from uuid import uuid4

from sqlalchemy import and_, func, select
from sqlalchemy.exc import IntegrityError

from app.agents.fraud import evaluate_fraud
from app.db.models import IdempotencyKey, RiskDecision, RiskEvent, TransactionRecord
from app.db.session import db_session, is_db_configured
from app.models.schemas import (
    FraudSignalInput,
    TransactionCreateRequest,
    TransactionCreateResponse,
    TransactionDecision,
    TransactionRiskFeatures,
    TransactionStatusResponse,
    UPIScanPayee,
    UPIScanRequest,
    UPIScanResponse,
)
from app.utils.upi import classify_payee_type, is_valid_upi_id, parse_upi_scan_payload


class TransactionService:
    def __init__(
        self,
        trusted_domains: list[str],
        verified_merchant_upi_ids: list[str],
        known_personal_upi_ids: list[str],
        suspicious_note_keywords: list[str],
    ):
        self.trusted_domains = {d.strip().lower() for d in trusted_domains if d.strip()}
        self.verified_merchant_upi_ids = {
            item.strip().lower() for item in verified_merchant_upi_ids if item.strip()
        }
        self.known_personal_upi_ids = {
            item.strip().lower() for item in known_personal_upi_ids if item.strip()
        }
        self.suspicious_note_keywords = {
            item.strip().lower() for item in suspicious_note_keywords if item.strip()
        }

    def scan_upi_request(self, payload: UPIScanRequest) -> UPIScanResponse:
        params = parse_upi_scan_payload(payload.scan_payload)
        warnings: list[str] = []
        upi_id = (params.get("pa") or "").strip()
        payee_name = params.get("pn")
        note = params.get("tn")
        merchant_code = params.get("mc")

        amount: float | None = None
        amount_raw = params.get("am")
        if amount_raw:
            try:
                parsed_amount = float(amount_raw)
                if parsed_amount > 0:
                    amount = parsed_amount
                else:
                    warnings.append("Amount must be greater than zero.")
            except ValueError:
                warnings.append("Invalid amount format in scan payload.")

        if not upi_id or not is_valid_upi_id(upi_id):
            warnings.append("Missing or invalid payee UPI ID.")
            return UPIScanResponse(
                is_valid=False,
                payee=None,
                amount=amount,
                note=note,
                source_url=payload.source_url,
                raw_params=params,
                warnings=warnings,
            )

        payee_type = classify_payee_type(
            upi_id=upi_id,
            merchant_code=merchant_code,
            verified_merchant_upi_ids=self.verified_merchant_upi_ids,
            known_personal_upi_ids=self.known_personal_upi_ids,
        )

        return UPIScanResponse(
            is_valid=True,
            payee=UPIScanPayee(
                upi_id=upi_id,
                name=payee_name,
                payee_type=payee_type,
                is_merchant=payee_type == "merchant",
                merchant_code=merchant_code,
            ),
            amount=amount,
            note=note,
            source_url=payload.source_url,
            raw_params=params,
            warnings=warnings,
        )

    def create_transaction(self, request: TransactionCreateRequest) -> TransactionCreateResponse:
        if not is_db_configured():
            raise RuntimeError("DATABASE_URL is required for transaction persistence.")

        existing = self._fetch_by_idempotency(request.user_id, request.idempotency_key)
        if existing is not None:
            return existing

        payee_upi_id = request.payee_upi_id
        amount = request.amount
        note = request.note
        payee_name = request.payee_name
        merchant_code = request.merchant_code

        if request.scan_payload:
            scanned = self.scan_upi_request(
                UPIScanRequest(scan_payload=request.scan_payload, source_url=request.source_url)
            )
            if not scanned.is_valid or scanned.payee is None:
                raise ValueError("Scan payload is invalid and cannot be parsed into a UPI payment intent.")

            payee_upi_id = payee_upi_id or scanned.payee.upi_id
            amount = amount if amount is not None else scanned.amount
            note = note or scanned.note
            payee_name = payee_name or scanned.payee.name
            merchant_code = merchant_code or scanned.payee.merchant_code

        if not payee_upi_id or not is_valid_upi_id(payee_upi_id):
            raise ValueError("A valid payee UPI ID is required.")
        if amount is None or amount <= 0:
            raise ValueError("A positive transaction amount is required.")

        normalized_payee = payee_upi_id.strip().lower()
        payee_type = classify_payee_type(
            upi_id=normalized_payee,
            merchant_code=merchant_code,
            verified_merchant_upi_ids=self.verified_merchant_upi_ids,
            known_personal_upi_ids=self.known_personal_upi_ids,
        )
        is_merchant = payee_type == "merchant"

        features = self._build_risk_features(
            user_id=request.user_id,
            payee_upi_id=normalized_payee,
            amount=amount,
            note=note,
            call_active=request.call_active,
            source_url=request.source_url,
            initiated_at=request.initiated_at,
            unusual_hour_override=request.unusual_hour,
            payee_type=payee_type,
        )

        fraud_result = evaluate_fraud(
            FraudSignalInput(
                user_id=request.user_id,
                merchant_name=payee_name or normalized_payee,
                amount=amount,
                timestamp=request.initiated_at,
                is_new_merchant=features.new_payee,
                high_amount_vs_user_baseline=features.high_amount_vs_user_baseline,
                unusual_hour=features.unusual_time,
                suspicious_note=features.suspicious_note,
                call_active=features.call_active,
                source_url=request.source_url,
                untrusted_source_link=features.untrusted_source_link,
                repeated_attempts=3 if features.rapid_retries else 1,
                rapid_retries=features.rapid_retries,
                payee_type=payee_type,
                merchant_verified=normalized_payee in self.verified_merchant_upi_ids,
            ),
            trusted_domains=list(self.trusted_domains),
        )

        decision = self._decision_from_score(
            risk_score=fraud_result.risk_score,
            risk_status=fraud_result.status,
            reasons=fraud_result.reasons,
            recommended_action=fraud_result.recommended_action,
        )

        if decision.action == "allow":
            state = "allowed"
        elif decision.action == "step_up":
            state = "step_up_required"
        elif decision.action == "hold":
            state = "on_hold"
        else:
            state = "blocked"

        transaction_id = str(uuid4())
        initiated_at = request.initiated_at
        if initiated_at.tzinfo is None:
            initiated_at = initiated_at.replace(tzinfo=UTC)

        tx_row = TransactionRecord(
            transaction_id=transaction_id,
            user_id=request.user_id,
            state=state,
            amount=amount,
            payer_upi_id=request.payer_upi_id.strip().lower(),
            payee_upi_id=normalized_payee,
            payee_type=payee_type,
            is_merchant=is_merchant,
            source_url=request.source_url,
            note=note,
            initiated_at=initiated_at,
        )

        event_row = RiskEvent(
            transaction_id=transaction_id,
            new_payee=features.new_payee,
            high_amount_vs_user_baseline=features.high_amount_vs_user_baseline,
            unusual_time=features.unusual_time,
            suspicious_note=features.suspicious_note,
            call_active=features.call_active,
            untrusted_source_link=features.untrusted_source_link,
            rapid_retries=features.rapid_retries,
            payee_type=features.payee_type,
        )

        decision_row = RiskDecision(
            transaction_id=transaction_id,
            risk_score=decision.risk_score,
            risk_status=decision.risk_status,
            action=decision.action,
            reasons=decision.reasons,
            recommended_action=decision.recommended_action,
        )

        idem_row = IdempotencyKey(
            user_id=request.user_id,
            idempotency_key=request.idempotency_key,
            transaction_id=transaction_id,
        )

        try:
            with db_session() as session:
                session.add(tx_row)
                session.flush()
                session.add(event_row)
                session.add(decision_row)
                session.add(idem_row)
        except IntegrityError:
            existing = self._fetch_by_idempotency(request.user_id, request.idempotency_key)
            if existing is not None:
                return existing
            raise

        return self._create_response(tx_row, decision_row, event_row)

    def confirm_transaction(self, transaction_id: str, user_id: str) -> TransactionStatusResponse:
        if not is_db_configured():
            raise RuntimeError("DATABASE_URL is required for transaction persistence.")

        with db_session() as session:
            tx_row = session.execute(
                select(TransactionRecord)
                .where(TransactionRecord.transaction_id == transaction_id)
                .with_for_update()
            ).scalar_one_or_none()

            if tx_row is None:
                raise KeyError("Transaction not found")
            if tx_row.user_id != user_id:
                raise ValueError("Transaction does not belong to requesting user.")

            if tx_row.state in {"allowed", "step_up_required"}:
                tx_row.state = "settled"
                tx_row.updated_at = datetime.now(UTC)
            elif tx_row.state == "settled":
                pass
            elif tx_row.state in {"blocked", "on_hold"}:
                raise ValueError("Blocked or on-hold transactions cannot be confirmed.")
            else:
                raise ValueError("Transaction is not in a confirmable state.")

            decision_row, event_row = self._load_related(session, transaction_id)
            return self._status_response(tx_row, decision_row, event_row)

    def get_transaction(self, transaction_id: str) -> TransactionStatusResponse:
        if not is_db_configured():
            raise RuntimeError("DATABASE_URL is required for transaction persistence.")

        with db_session() as session:
            tx_row = session.execute(
                select(TransactionRecord).where(TransactionRecord.transaction_id == transaction_id)
            ).scalar_one_or_none()
            if tx_row is None:
                raise KeyError("Transaction not found")

            decision_row, event_row = self._load_related(session, transaction_id)
            return self._status_response(tx_row, decision_row, event_row)

    def _fetch_by_idempotency(self, user_id: str, idempotency_key: str) -> TransactionCreateResponse | None:
        if not is_db_configured():
            return None

        with db_session() as session:
            idem_row = session.execute(
                select(IdempotencyKey).where(
                    and_(
                        IdempotencyKey.user_id == user_id,
                        IdempotencyKey.idempotency_key == idempotency_key,
                    )
                )
            ).scalar_one_or_none()

            if idem_row is None:
                return None

            tx_row = session.execute(
                select(TransactionRecord).where(TransactionRecord.transaction_id == idem_row.transaction_id)
            ).scalar_one_or_none()
            if tx_row is None:
                return None

            decision_row, event_row = self._load_related(session, tx_row.transaction_id)
            return self._create_response(tx_row, decision_row, event_row)

    def _load_related(self, session, transaction_id: str) -> tuple[RiskDecision, RiskEvent]:
        decision_row = session.execute(
            select(RiskDecision).where(RiskDecision.transaction_id == transaction_id)
        ).scalar_one_or_none()
        event_row = session.execute(
            select(RiskEvent).where(RiskEvent.transaction_id == transaction_id)
        ).scalar_one_or_none()

        if decision_row is None or event_row is None:
            raise KeyError("Transaction risk records not found")

        return decision_row, event_row

    def _decision_from_score(
        self,
        risk_score: int,
        risk_status: str,
        reasons: list[str],
        recommended_action: str,
    ) -> TransactionDecision:
        if risk_score <= 30:
            action = "allow"
        elif risk_score <= 60:
            action = "step_up"
        elif risk_score <= 80:
            action = "hold"
        else:
            action = "block"

        return TransactionDecision(
            risk_score=risk_score,
            risk_status=risk_status,
            action=action,
            reasons=reasons,
            recommended_action=recommended_action,
        )

    def _build_risk_features(
        self,
        user_id: str,
        payee_upi_id: str,
        amount: float,
        note: str | None,
        call_active: bool,
        source_url: str | None,
        initiated_at: datetime,
        unusual_hour_override: bool | None,
        payee_type: str,
    ) -> TransactionRiskFeatures:
        with db_session() as session:
            previous_payees = set(
                session.execute(
                    select(TransactionRecord.payee_upi_id).where(TransactionRecord.user_id == user_id)
                ).scalars()
            )
            new_payee = payee_upi_id not in previous_payees

            settled_amounts = list(
                session.execute(
                    select(TransactionRecord.amount).where(
                        and_(
                            TransactionRecord.user_id == user_id,
                            TransactionRecord.state == "settled",
                        )
                    )
                ).scalars()
            )

            if settled_amounts:
                amount_baseline = median(settled_amounts)
                high_amount_vs_user_baseline = amount >= (amount_baseline * 2.5)
            else:
                high_amount_vs_user_baseline = amount >= 25000

            retry_window_start = datetime.now(UTC) - timedelta(minutes=10)
            retry_count = session.execute(
                select(func.count(TransactionRecord.transaction_id)).where(
                    and_(
                        TransactionRecord.user_id == user_id,
                        TransactionRecord.payee_upi_id == payee_upi_id,
                        TransactionRecord.updated_at >= retry_window_start,
                    )
                )
            ).scalar_one()
            rapid_retries = retry_count >= 2

        if unusual_hour_override is None:
            tx_hour = initiated_at.hour
            unusual_time = tx_hour < 6 or tx_hour >= 23
        else:
            unusual_time = unusual_hour_override

        note_text = (note or "").lower()
        suspicious_note = any(keyword in note_text for keyword in self.suspicious_note_keywords)
        untrusted_source_link = self._is_untrusted_source(source_url)

        return TransactionRiskFeatures(
            new_payee=new_payee,
            high_amount_vs_user_baseline=high_amount_vs_user_baseline,
            unusual_time=unusual_time,
            suspicious_note=suspicious_note,
            call_active=call_active,
            untrusted_source_link=untrusted_source_link,
            rapid_retries=rapid_retries,
            payee_type=payee_type,
        )

    def _is_untrusted_source(self, source_url: str | None) -> bool:
        if not source_url:
            return False

        parsed = urlparse(source_url)
        host = parsed.netloc.lower().strip()
        if not host:
            return True

        return host not in self.trusted_domains

    def _create_response(
        self,
        tx_row: TransactionRecord,
        decision_row: RiskDecision,
        event_row: RiskEvent,
    ) -> TransactionCreateResponse:
        return TransactionCreateResponse(
            transaction_id=tx_row.transaction_id,
            state=tx_row.state,
            decision=TransactionDecision(
                risk_score=decision_row.risk_score,
                risk_status=decision_row.risk_status,
                action=decision_row.action,
                reasons=list(decision_row.reasons or []),
                recommended_action=decision_row.recommended_action,
            ),
            risk_features=TransactionRiskFeatures(
                new_payee=event_row.new_payee,
                high_amount_vs_user_baseline=event_row.high_amount_vs_user_baseline,
                unusual_time=event_row.unusual_time,
                suspicious_note=event_row.suspicious_note,
                call_active=event_row.call_active,
                untrusted_source_link=event_row.untrusted_source_link,
                rapid_retries=event_row.rapid_retries,
                payee_type=event_row.payee_type,
            ),
            payee_type=tx_row.payee_type,
            is_merchant=tx_row.is_merchant,
            requires_step_up=tx_row.state == "step_up_required",
        )

    def _status_response(
        self,
        tx_row: TransactionRecord,
        decision_row: RiskDecision,
        event_row: RiskEvent,
    ) -> TransactionStatusResponse:
        return TransactionStatusResponse(
            transaction_id=tx_row.transaction_id,
            user_id=tx_row.user_id,
            state=tx_row.state,
            amount=tx_row.amount,
            payer_upi_id=tx_row.payer_upi_id,
            payee_upi_id=tx_row.payee_upi_id,
            payee_type=tx_row.payee_type,
            is_merchant=tx_row.is_merchant,
            decision=TransactionDecision(
                risk_score=decision_row.risk_score,
                risk_status=decision_row.risk_status,
                action=decision_row.action,
                reasons=list(decision_row.reasons or []),
                recommended_action=decision_row.recommended_action,
            ),
            risk_features=TransactionRiskFeatures(
                new_payee=event_row.new_payee,
                high_amount_vs_user_baseline=event_row.high_amount_vs_user_baseline,
                unusual_time=event_row.unusual_time,
                suspicious_note=event_row.suspicious_note,
                call_active=event_row.call_active,
                untrusted_source_link=event_row.untrusted_source_link,
                rapid_retries=event_row.rapid_retries,
                payee_type=event_row.payee_type,
            ),
            updated_at=tx_row.updated_at,
        )

