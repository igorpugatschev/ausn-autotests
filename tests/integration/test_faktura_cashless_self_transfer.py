"""Integration regression for Faktura cashless self-transfer mapping."""

import json
import time
import uuid
from collections.abc import Iterator
from datetime import UTC
from datetime import date
from datetime import datetime
from decimal import Decimal
from typing import Any
from typing import Literal

import allure
import pytest
from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field
from sqlalchemy import text

from src.clients.database import DatabaseSession
from src.clients.database import FrontModuleSession
from src.config.settings import settings


INN = "900000000031"
PAYER_ACCOUNT = "40802810000870003498"
PAYEE_ACCOUNT = "40802810000870009999"
BANK_BIC = "044525845"
AMOUNT = Decimal("15000.00")
OPERATION_DATE = "2026-06-22"
POLL_TIMEOUT_SECONDS = 180
POLL_INTERVAL_SECONDS = 5


class OperationSide(BaseModel):
    """Core operation side persisted in operations.data."""

    model_config = ConfigDict(extra="allow")

    account: str | None = None
    inn: str | None = None
    name: str | None = None


class CoreOperationData(BaseModel):
    """Relevant contract fields for operation-categorizer.operation-in payload."""

    model_config = ConfigDict(extra="allow")

    id: str
    traceId: str | None = None
    inn: str
    amount: Decimal
    cashFlowDirection: Literal["INCOMING", "OUTGOING"] | None = None
    accountNumber: str
    operationType: str
    paymentPurpose: str | None = None
    operationIdempotencyKey: str = Field(..., description="Idempotency key from DBO integration")
    operationDocId: str
    payer: OperationSide | None = None
    recipient: OperationSide | str | None = None
    payerAccount: str | None = None
    payerInn: str | None = None
    recipientAccount: str | None = None
    recipientInn: str | None = None
    chargeDate: str | float | int | None = None
    drawDate: str | float | int | None = None


class FrontOperationRow(BaseModel):
    """Relevant fields persisted in front-module.operations."""

    model_config = ConfigDict(extra="allow")

    trace_id: str
    operation_id: str
    amount: Decimal
    payment_purpose: str | None = None
    cash_flow_direction: Literal["INCOMING", "OUTGOING"]
    account_number: str
    charge_date: str | float | int | date | None = None
    draw_date: str | float | int | date | None = None


@pytest.fixture
def dbo_db_session() -> Iterator[DatabaseSession]:
    """Session for dbo-integration database."""
    if not settings.db_password:
        pytest.skip("DB password is not configured: set DB_PASSWORD or provide project .env")
    db = DatabaseSession(database="dbo-integration")
    yield db
    db.close()


@pytest.fixture
def core_operation_db_session() -> Iterator[DatabaseSession]:
    """Session for ausn-core database."""
    if not settings.db_password:
        pytest.skip("DB password is not configured: set DB_PASSWORD or provide project .env")
    db = DatabaseSession(database="ausn-core")
    yield db
    db.close()


@pytest.fixture
def front_operation_db_session() -> Iterator[DatabaseSession]:
    """Session for front-module database."""
    if not settings.db_password:
        pytest.skip("DB password is not configured: set DB_PASSWORD or provide project .env")
    db = FrontModuleSession()
    yield db
    db.close()


def _execute(db: DatabaseSession, query: str, params: dict[str, Any] | None = None) -> None:
    with db.session() as session:
        session.execute(text(query), params or {})
        session.commit()


def _fetch_all(db: DatabaseSession, query: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    with db.session() as session:
        rows = session.execute(text(query), params or {}).mappings().all()
    return [dict(row) for row in rows]


def _unique_operation_doc_id() -> str:
    return f"qa-pkausn-1802-{uuid.uuid4().hex[:12]}"


def _unique_offset() -> int:
    return 1_802_000_000_000 + int(time.time() * 1000) % 1_000_000_000


def _operation_keys(operation_doc_id: str) -> tuple[str, str]:
    return (
        f"{INN}_{operation_doc_id}_0",
        f"{INN}_{operation_doc_id}_1",
    )


def _build_cashless_self_transfer_raw(operation_doc_id: str, offset: int) -> str:
    """Build raw Faktura event matching PKAUSN-1802 contract source."""
    return json.dumps(
        [
            {
                "bank-bic": BANK_BIC,
                "client-inn": INN,
                "offset": offset,
                "status": "NEW",
                "operation": {
                    "id": operation_doc_id,
                    "date": OPERATION_DATE,
                    "doc-number": "24",
                    "operation-type": "01",
                    "payment-info": "PKAUSN-1802 self transfer",
                    "turnover-debit": {
                        "value": str(AMOUNT),
                        "turnover-national": None,
                    },
                    "turnover-credit": None,
                    "appendix": {
                        "bank-order": None,
                        "cash-document": None,
                        "cashless-document": {
                            "amount": {
                                "value": str(AMOUNT),
                                "currency": "RUB",
                                "purpose-code": None,
                                "amount-credit": {
                                    "value": str(AMOUNT),
                                },
                                "amount-national": None,
                            },
                            "operation-type": "01",
                            "payment-info": "PKAUSN-1802 self transfer",
                            "payer": {
                                "name": "QA Payer",
                                "inn": INN,
                                "kpp": None,
                                "account": {
                                    "number": PAYER_ACCOUNT,
                                    "bank": {
                                        "account-number": "30101810745374525845",
                                        "bic": BANK_BIC,
                                        "name": "QA Bank",
                                        "inn": "4346001485",
                                    },
                                },
                            },
                            "payee": {
                                "name": "QA Payee",
                                "inn": INN,
                                "kpp": None,
                                "account": {
                                    "number": PAYEE_ACCOUNT,
                                    "bank": {
                                        "account-number": "30101810745374525845",
                                        "bic": BANK_BIC,
                                        "name": "QA Bank",
                                        "inn": "4346001485",
                                    },
                                },
                            },
                            "tax-info": None,
                        },
                        "memo-order": None,
                        "payment-order": None,
                    },
                    "swift-message": None,
                },
            },
        ],
        ensure_ascii=False,
    )


def _cleanup_case(
    dbo_db_session: DatabaseSession,
    core_db_session: DatabaseSession,
    front_db_session: DatabaseSession,
    operation_doc_id: str,
    offset: int,
) -> None:
    incoming_key, outgoing_key = _operation_keys(operation_doc_id)
    operation_base_id = f"{INN}_{operation_doc_id}"

    _execute(
        front_db_session,
        """
        DELETE FROM markup_items
        WHERE operation_id IN (
            SELECT id
            FROM operations
            WHERE trace_id IN (:incoming_key, :outgoing_key)
               OR operation_id = :operation_doc_id
        );

        DELETE FROM operations_to_reprocess
        WHERE operation_id IN (
            SELECT id
            FROM operations
            WHERE trace_id IN (:incoming_key, :outgoing_key)
               OR operation_id = :operation_doc_id
        );

        WITH deleted_operations AS (
            DELETE FROM operations
            WHERE trace_id IN (:incoming_key, :outgoing_key)
               OR operation_id = :operation_doc_id
            RETURNING payer_id, recipient_id
        )
        DELETE FROM operation_side
        WHERE id IN (
            SELECT payer_id FROM deleted_operations WHERE payer_id IS NOT NULL
            UNION
            SELECT recipient_id FROM deleted_operations WHERE recipient_id IS NOT NULL
        )
          AND NOT EXISTS (
            SELECT 1
            FROM operations
            WHERE payer_id = operation_side.id
               OR recipient_id = operation_side.id
        );
        """,
        {
            "operation_doc_id": operation_doc_id,
            "incoming_key": incoming_key,
            "outgoing_key": outgoing_key,
        },
    )
    _execute(
        core_db_session,
        """
        DELETE FROM operations_history
        WHERE operation_id IN (
            SELECT id
            FROM operations
            WHERE data->>'id' = :operation_doc_id
               OR data->>'operationDocId' = :operation_doc_id
               OR data->>'traceId' IN (:incoming_key, :outgoing_key)
               OR data->>'operationIdempotencyKey' IN (:incoming_key, :outgoing_key)
               OR id IN (:operation_base_id, :incoming_key, :outgoing_key)
        );

        DELETE FROM operations_cancel
        WHERE document_id IN (:operation_doc_id, :operation_base_id, :incoming_key, :outgoing_key);

        DELETE FROM operations
        WHERE data->>'id' = :operation_doc_id
           OR data->>'operationDocId' = :operation_doc_id
           OR data->>'traceId' IN (:incoming_key, :outgoing_key)
           OR data->>'operationIdempotencyKey' IN (:incoming_key, :outgoing_key)
           OR id IN (:operation_base_id, :incoming_key, :outgoing_key);
        """,
        {
            "operation_doc_id": operation_doc_id,
            "operation_base_id": operation_base_id,
            "incoming_key": incoming_key,
            "outgoing_key": outgoing_key,
        },
    )
    _execute(
        dbo_db_session,
        """
        DELETE FROM ausn_dbo_integration.faktura_operations
        WHERE transaction_id = :operation_doc_id
           OR "offset" = :offset;
        """,
        {
            "operation_doc_id": operation_doc_id,
            "offset": offset,
        },
    )


def _insert_pending_faktura_operation(
    dbo_db_session: DatabaseSession,
    operation_doc_id: str,
    offset: int,
) -> None:
    _execute(
        dbo_db_session,
        """
        INSERT INTO ausn_dbo_integration.faktura_operations (
            id,
            inn,
            transaction_id,
            "offset",
            raw_data,
            core_sync_status,
            error_message,
            created_at,
            updated_at,
            dbo_status
        )
        VALUES (
            CAST(:id AS uuid),
            :inn,
            :operation_doc_id,
            :offset,
            CAST(:raw_data AS jsonb),
            'PENDING',
            NULL,
            NOW(),
            NOW(),
            'NEW'
        );
        """,
        {
            "id": str(uuid.uuid4()),
            "inn": INN,
            "operation_doc_id": operation_doc_id,
            "offset": offset,
            "raw_data": _build_cashless_self_transfer_raw(operation_doc_id, offset),
        },
    )


def _fetch_core_operations(core_db_session: DatabaseSession, operation_doc_id: str) -> list[dict[str, Any]]:
    incoming_key, outgoing_key = _operation_keys(operation_doc_id)
    return _fetch_all(
        core_db_session,
        """
        SELECT id, inn, status, data
        FROM operations
        WHERE id IN (:incoming_key, :outgoing_key)
           OR data->>'id' = :operation_doc_id
           OR data->>'operationDocId' = :operation_doc_id
           OR data->>'traceId' IN (:incoming_key, :outgoing_key)
           OR data->>'operationIdempotencyKey' IN (:incoming_key, :outgoing_key)
        ORDER BY id
        """,
        {
            "operation_doc_id": operation_doc_id,
            "incoming_key": incoming_key,
            "outgoing_key": outgoing_key,
        },
    )


def _fetch_front_operations(front_db_session: DatabaseSession, operation_doc_id: str) -> list[dict[str, Any]]:
    incoming_key, outgoing_key = _operation_keys(operation_doc_id)
    return _fetch_all(
        front_db_session,
        """
        SELECT
            trace_id,
            operation_id,
            cash_flow_direction,
            account_number,
            amount,
            payment_purpose,
            draw_date,
            charge_date
        FROM operations
        WHERE trace_id IN (:incoming_key, :outgoing_key)
           OR operation_id = :operation_doc_id
        ORDER BY trace_id
        """,
        {
            "operation_doc_id": operation_doc_id,
            "incoming_key": incoming_key,
            "outgoing_key": outgoing_key,
        },
    )


def _wait_for_core_operations(core_db_session: DatabaseSession, operation_doc_id: str) -> list[dict[str, Any]]:
    deadline = time.monotonic() + POLL_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        rows = _fetch_core_operations(core_db_session, operation_doc_id)
        if len(rows) >= 2:
            return rows
        time.sleep(POLL_INTERVAL_SECONDS)
    return _fetch_core_operations(core_db_session, operation_doc_id)


def _wait_for_front_operations(front_db_session: DatabaseSession, operation_doc_id: str) -> list[dict[str, Any]]:
    deadline = time.monotonic() + POLL_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        rows = _fetch_front_operations(front_db_session, operation_doc_id)
        if len(rows) >= 2:
            return rows
        time.sleep(POLL_INTERVAL_SECONDS)
    return _fetch_front_operations(front_db_session, operation_doc_id)


def _fetch_dbo_status(dbo_db_session: DatabaseSession, operation_doc_id: str) -> dict[str, Any] | None:
    rows = _fetch_all(
        dbo_db_session,
        """
        SELECT core_sync_status, error_message
        FROM ausn_dbo_integration.faktura_operations
        WHERE transaction_id = :operation_doc_id
        """,
        {"operation_doc_id": operation_doc_id},
    )
    return rows[0] if rows else None


def _operation_data_by_key(rows: list[dict[str, Any]]) -> dict[str, CoreOperationData]:
    result: dict[str, CoreOperationData] = {}
    for row in rows:
        data = row["data"]
        if isinstance(data, str):
            data = json.loads(data)
        data = dict(data)
        data.setdefault("inn", row["inn"])
        data.setdefault("operationIdempotencyKey", row["id"])
        data.setdefault("operationDocId", data.get("id"))
        model = CoreOperationData.model_validate(data)
        result[model.operationIdempotencyKey] = model
    return result


def _front_operation_by_key(rows: list[dict[str, Any]]) -> dict[str, FrontOperationRow]:
    result: dict[str, FrontOperationRow] = {}
    for row in rows:
        model = FrontOperationRow.model_validate(row)
        result[model.trace_id] = model
    return result


def _same_date(value: str | float | int | date | None, expected_date: str) -> bool:
    if value is None:
        return False
    if isinstance(value, datetime):
        return value.date().isoformat() == expected_date
    if isinstance(value, date):
        return value.isoformat() == expected_date
    if isinstance(value, int | float):
        timestamp = float(value)
        if timestamp > 10_000_000_000:
            timestamp /= 1000
        return datetime.fromtimestamp(timestamp, UTC).date().isoformat() == expected_date
    return value.startswith(expected_date)


@allure.feature("DBO integration - Faktura operations")
@allure.story("PKAUSN-1802 - cashless self-transfer maps to incoming and outgoing operations")
@pytest.mark.integration
@pytest.mark.kafka
@pytest.mark.slow
@pytest.mark.pkausn_1802
class TestFakturaCashlessSelfTransfer:
    @allure.title("TC-1802-01: cashless self-transfer creates INCOMING and OUTGOING operations in core and front")
    def test_cashless_self_transfer_creates_incoming_and_outgoing_operations(
        self,
        dbo_db_session: DatabaseSession,
        core_operation_db_session: DatabaseSession,
        front_operation_db_session: DatabaseSession,
    ) -> None:
        """Contract: Jira PKAUSN-1802 and ausn-dbo-integration commit d8e8626."""
        operation_doc_id = _unique_operation_doc_id()
        offset = _unique_offset()
        incoming_key, outgoing_key = _operation_keys(operation_doc_id)

        _cleanup_case(dbo_db_session, core_operation_db_session, front_operation_db_session, operation_doc_id, offset)
        try:
            _insert_pending_faktura_operation(dbo_db_session, operation_doc_id, offset)

            rows = _wait_for_core_operations(core_operation_db_session, operation_doc_id)
            if len(rows) < 2:
                dbo_status = _fetch_dbo_status(dbo_db_session, operation_doc_id)
                pytest.fail(
                    "Expected two core operations for Faktura self-transfer, "
                    f"found {len(rows)} rows; dbo_status={dbo_status}",
                )

            by_key = _operation_data_by_key(rows)
            assert set(by_key) == {incoming_key, outgoing_key}

            incoming = by_key[incoming_key]
            assert incoming.operationDocId == operation_doc_id
            assert incoming.traceId == incoming_key
            assert incoming.inn == INN
            assert incoming.amount == AMOUNT
            assert incoming.accountNumber == PAYEE_ACCOUNT
            assert _same_date(incoming.chargeDate, OPERATION_DATE)
            assert incoming.drawDate is None
            assert incoming.payerAccount == PAYER_ACCOUNT
            assert incoming.payerInn == INN
            assert incoming.recipientAccount == PAYEE_ACCOUNT
            assert incoming.recipientInn == INN

            outgoing = by_key[outgoing_key]
            assert outgoing.operationDocId == operation_doc_id
            assert outgoing.traceId == outgoing_key
            assert outgoing.inn == INN
            assert outgoing.amount == AMOUNT
            assert outgoing.accountNumber == PAYER_ACCOUNT
            assert _same_date(outgoing.drawDate, OPERATION_DATE)
            assert outgoing.chargeDate is None
            assert outgoing.payerAccount == PAYER_ACCOUNT
            assert outgoing.payerInn == INN
            assert outgoing.recipientAccount == PAYEE_ACCOUNT
            assert outgoing.recipientInn == INN

            front_rows = _wait_for_front_operations(front_operation_db_session, operation_doc_id)
            if len(front_rows) < 2:
                pytest.fail(
                    f"Expected two front-module operations for Faktura self-transfer, found {len(front_rows)} rows",
                )

            front_by_key = _front_operation_by_key(front_rows)
            assert set(front_by_key) == {incoming_key, outgoing_key}

            front_incoming = front_by_key[incoming_key]
            assert front_incoming.operation_id == operation_doc_id
            assert front_incoming.cash_flow_direction == "INCOMING"
            assert front_incoming.amount == AMOUNT
            assert front_incoming.account_number == PAYEE_ACCOUNT
            assert front_incoming.payment_purpose == "PKAUSN-1802 self transfer"
            assert _same_date(front_incoming.charge_date, OPERATION_DATE)
            assert front_incoming.draw_date is None

            front_outgoing = front_by_key[outgoing_key]
            assert front_outgoing.operation_id == operation_doc_id
            assert front_outgoing.cash_flow_direction == "OUTGOING"
            assert front_outgoing.amount == AMOUNT
            assert front_outgoing.account_number == PAYER_ACCOUNT
            assert front_outgoing.payment_purpose == "PKAUSN-1802 self transfer"
            assert _same_date(front_outgoing.draw_date, OPERATION_DATE)
            assert front_outgoing.charge_date is None
        finally:
            _cleanup_case(
                dbo_db_session, core_operation_db_session, front_operation_db_session, operation_doc_id, offset
            )
