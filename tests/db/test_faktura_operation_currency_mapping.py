"""
DB integration checks for Faktura operation currency mapping.

Contract sources:
    - Jira PKAUSN-1826.
    - GitLab ausn-dbo-integration MR !41.
    - C:\\work\\ausn\\ausn-dbo-integration mapper and product tests.

The test owns rows with transaction_id prefix qa-pkausn-1826 and cleans them up.
"""

from __future__ import annotations

import json
import os
import time
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

import allure
import pytest
from sqlalchemy import bindparam
from sqlalchemy import text

from src.clients.database import DatabaseSession


FIXTURES_DIR = Path(
    os.environ.get(
        "AUSN_DBO_INTEGRATION_FIXTURES_DIR",
        r"C:\work\ausn\ausn-dbo-integration\src\test\resources\json",
    ),
)
TEST_PREFIX = "qa-pkausn-1826"
REGISTERED_AUSN_INN = "9000000027"


@pytest.fixture
def dbo_db_session() -> DatabaseSession:
    db = DatabaseSession(database="dbo-integration")
    yield db
    db.close()


def _fetch_one(
    db_session: DatabaseSession,
    query: str,
    params: dict[str, Any] | None = None,
    *,
    expanding: dict[str, list[Any]] | None = None,
) -> dict[str, Any] | None:
    statement = text(query)
    if expanding:
        statement = statement.bindparams(*(bindparam(key, expanding=True) for key in expanding))
        params = {**(params or {}), **expanding}
    with db_session.session() as session:
        row = session.execute(statement, params or {}).mappings().first()
    return dict(row) if row else None


def _execute(
    db_session: DatabaseSession,
    query: str,
    params: dict[str, Any] | None = None,
    *,
    expanding: dict[str, list[Any]] | None = None,
) -> None:
    statement = text(query)
    if expanding:
        statement = statement.bindparams(*(bindparam(key, expanding=True) for key in expanding))
        params = {**(params or {}), **expanding}
    with db_session.session() as session:
        session.execute(statement, params or {})
        session.commit()


def _new_offset() -> int:
    return int(time.time() * 1000) + uuid.uuid4().int % 1000


def _load_faktura_event(fixture_name: str, *, inn: str, operation_id: str, offset: int) -> dict[str, Any]:
    fixture_path = FIXTURES_DIR / fixture_name
    if not fixture_path.exists():
        pytest.skip(f"Product Faktura fixture is missing: {fixture_path}")

    raw = json.loads(fixture_path.read_text(encoding="utf-8"))
    event = raw[0] if isinstance(raw, list) else raw
    event["offset"] = offset
    event["status"] = "NEW"
    event["client-inn"] = inn

    operation = event["operation"]
    operation["id"] = operation_id
    operation["ref-id"] = str(uuid.uuid4())

    appendix = operation.get("appendix") or {}
    cashless = appendix.get("cashless-document")
    if cashless:
        payer = cashless.get("payer") or {}
        payer["inn"] = inn
        payer["name"] = "QA PKAUSN-1826 PAYER"
        payee = cashless.get("payee") or {}
        payee["name"] = "QA PKAUSN-1826 PAYEE"

    memo_order = appendix.get("memo-order")
    if memo_order:
        for side_name in ("memo-order-debit", "memo-order-credit"):
            accounts = (memo_order.get(side_name) or {}).get("memo-order-account") or []
            for account in accounts:
                account["account-name"] = f"QA PKAUSN-1826 {side_name}"

    correspondent = operation.get("correspondent")
    if correspondent:
        correspondent["name"] = "QA PKAUSN-1826 CORRESPONDENT"

    raw_data = json.dumps(event, ensure_ascii=False)
    assert '"RUR"' in raw_data, "PKAUSN-1826 fixture must contain RUR before publishing"
    return event


def _lookup_ids(inn: str, operation_id: str) -> list[str]:
    return [operation_id, f"{inn}_{operation_id}", f"{inn}_{operation_id}_1"]


def _insert_faktura_operation(
    dbo_db_session: DatabaseSession,
    *,
    row_id: str,
    inn: str,
    transaction_id: str,
    offset: int,
    raw_data: dict[str, Any],
) -> None:
    _execute(
        dbo_db_session,
        """
        INSERT INTO ausn_dbo_integration.faktura_operations(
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
            CAST(:row_id AS uuid),
            :inn,
            :transaction_id,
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
            "row_id": row_id,
            "inn": inn,
            "transaction_id": transaction_id,
            "offset": offset,
            "raw_data": json.dumps(raw_data, ensure_ascii=False),
        },
    )


def _fetch_dbo_status(dbo_db_session: DatabaseSession, inn: str, transaction_id: str) -> dict[str, Any] | None:
    return _fetch_one(
        dbo_db_session,
        """
        SELECT core_sync_status, dbo_status, error_message
        FROM ausn_dbo_integration.faktura_operations
        WHERE inn = :inn AND transaction_id = :transaction_id
        """,
        {"inn": inn, "transaction_id": transaction_id},
    )


def _fetch_taxpayer_registry(core_db_session: DatabaseSession, inn: str) -> dict[str, Any] | None:
    return _fetch_one(
        core_db_session,
        """
        SELECT inn, periods
        FROM taxpayer_registry
        WHERE inn = :inn
          AND EXISTS (
              SELECT 1
              FROM jsonb_array_elements(COALESCE(periods, '[]'::jsonb)) AS period
              WHERE (period->>'actualStartDate')::date <= CURRENT_DATE
                AND (
                    period->>'actualEndDate' IS NULL
                    OR period->>'actualEndDate' = ''
                    OR (period->>'actualEndDate')::date >= CURRENT_DATE
                )
          )
        """,
        {"inn": inn},
    )


def _fetch_front_taxpayer(front_db_session: DatabaseSession, inn: str) -> dict[str, Any] | None:
    return _fetch_one(
        front_db_session,
        """
        SELECT id::text AS id, inn
        FROM taxpayers
        WHERE inn = :inn
        """,
        {"inn": inn},
    )


def _fetch_core_operation(
    core_db_session: DatabaseSession,
    *,
    inn: str,
    operation_id: str,
) -> dict[str, Any] | None:
    lookup_ids = _lookup_ids(inn, operation_id)
    return _fetch_one(
        core_db_session,
        """
        SELECT
            id,
            status,
            data->>'currencyCode' AS currency_code,
            data->>'foreignCurrencyAmount' AS foreign_currency_amount,
            data->>'exchangeRate' AS exchange_rate,
            data->>'traceId' AS trace_id,
            data->>'id' AS operation_id
        FROM operations
        WHERE inn = :inn
          AND (
              id IN :lookup_ids
              OR data->>'id' = :operation_id
              OR data->>'traceId' IN :lookup_ids
              OR data->>'operationDocId' = :operation_id
              OR data->>'operationIdempotencyKey' IN :lookup_ids
          )
        ORDER BY created_date DESC
        LIMIT 1
        """,
        {"inn": inn, "operation_id": operation_id},
        expanding={"lookup_ids": lookup_ids},
    )


def _fetch_front_operation(
    front_db_session: DatabaseSession,
    *,
    inn: str,
    operation_id: str,
) -> dict[str, Any] | None:
    lookup_ids = _lookup_ids(inn, operation_id)
    return _fetch_one(
        front_db_session,
        """
        SELECT
            o.id::text AS id,
            o.trace_id,
            o.operation_id,
            o.currency_code,
            o.foreign_currency_amount,
            o.exchange_rate,
            o.status,
            o.payer_id::text AS payer_id,
            o.recipient_id::text AS recipient_id
        FROM operations o
        JOIN taxpayers t ON t.id = o.taxpayer_id
        WHERE t.inn = :inn
          AND (o.trace_id IN :lookup_ids OR o.operation_id = :operation_id)
        ORDER BY o.created_at DESC
        LIMIT 1
        """,
        {"inn": inn, "operation_id": operation_id},
        expanding={"lookup_ids": lookup_ids},
    )


def _wait_for(fetch: Callable[[], dict[str, Any] | None], *, timeout: float = 120.0) -> dict[str, Any] | None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        row = fetch()
        if row is not None:
            return row
        time.sleep(3)
    return None


def _cleanup_front(front_db_session: DatabaseSession, *, inn: str, operation_id: str) -> None:
    lookup_ids = _lookup_ids(inn, operation_id)
    with front_db_session.session() as session:
        statement = text(
            """
            SELECT o.id::text AS id, o.payer_id::text AS payer_id, o.recipient_id::text AS recipient_id
            FROM operations o
            JOIN taxpayers t ON t.id = o.taxpayer_id
            WHERE t.inn = :inn
              AND (o.trace_id IN :lookup_ids OR o.operation_id = :operation_id)
            """,
        ).bindparams(bindparam("lookup_ids", expanding=True))
        rows = [
            dict(row)
            for row in session.execute(
                statement,
                {"inn": inn, "operation_id": operation_id, "lookup_ids": lookup_ids},
            ).mappings()
        ]

    operation_ids = [row["id"] for row in rows]
    side_ids = [side_id for row in rows for side_id in (row.get("payer_id"), row.get("recipient_id")) if side_id]
    if operation_ids:
        _execute(
            front_db_session,
            "DELETE FROM specific_item WHERE markup_item_id IN (SELECT id FROM markup_items WHERE operation_id IN :operation_ids)",
            expanding={"operation_ids": operation_ids},
        )
        _execute(
            front_db_session,
            "DELETE FROM markup_items WHERE operation_id IN :operation_ids",
            expanding={"operation_ids": operation_ids},
        )
        _execute(
            front_db_session,
            "DELETE FROM operations_to_reprocess WHERE operation_id IN :operation_ids",
            expanding={"operation_ids": operation_ids},
        )
        _execute(
            front_db_session,
            "DELETE FROM operations WHERE id IN :operation_ids",
            expanding={"operation_ids": operation_ids},
        )
    if side_ids:
        _execute(
            front_db_session,
            "DELETE FROM operation_side WHERE id IN :side_ids",
            expanding={"side_ids": side_ids},
        )


def _cleanup_case(
    dbo_db_session: DatabaseSession,
    core_db_session: DatabaseSession,
    front_db_session: DatabaseSession,
    *,
    inn: str,
    transaction_id: str,
    operation_id: str,
) -> None:
    _cleanup_front(front_db_session, inn=inn, operation_id=operation_id)
    lookup_ids = _lookup_ids(inn, operation_id)
    _execute(
        core_db_session,
        """
        DELETE FROM operations
        WHERE inn = :inn
          AND (
              id IN :lookup_ids
              OR data->>'id' = :operation_id
              OR data->>'traceId' IN :lookup_ids
              OR data->>'operationDocId' = :operation_id
              OR data->>'operationIdempotencyKey' IN :lookup_ids
          )
        """,
        {"inn": inn, "operation_id": operation_id},
        expanding={"lookup_ids": lookup_ids},
    )
    _execute(
        dbo_db_session,
        """
        DELETE FROM ausn_dbo_integration.faktura_operations
        WHERE inn = :inn AND transaction_id = :transaction_id
        """,
        {"inn": inn, "transaction_id": transaction_id},
    )


@allure.feature("DBO Integration — Faktura operations")
@allure.story("PKAUSN-1826 - RUR normalizes to RUB")
@pytest.mark.integration
@pytest.mark.slow
@pytest.mark.pkausn_1826
class TestFakturaOperationCurrencyMapping:
    """Regression coverage for PKAUSN-1826."""

    @allure.title("PKAUSN-1826: Faktura RUR operation is saved in core/front as RUB")
    @pytest.mark.parametrize(
        "case_id,fixture_name",
        [
            ("maritime_cashless", "maritime-bank-operation-rur.json"),
            ("memo_order", "memo-order-operation-rur.json"),
        ],
    )
    def test_faktura_rur_operation_is_saved_as_rub(
        self,
        dbo_db_session: DatabaseSession,
        core_db_session: DatabaseSession,
        front_db_session: DatabaseSession,
        case_id: str,
        fixture_name: str,
    ) -> None:
        """Источник: Jira PKAUSN-1826 и ausn-dbo-integration MR !41."""
        inn = REGISTERED_AUSN_INN
        if _fetch_taxpayer_registry(core_db_session, inn) is None:
            pytest.skip(f"Registered AUSN taxpayer registry is missing for inn={inn}")
        if _fetch_front_taxpayer(front_db_session, inn) is None:
            pytest.skip(f"Front taxpayer is missing for inn={inn}")

        operation_id = f"{TEST_PREFIX}-{case_id}-{uuid.uuid4().hex[:8]}"
        transaction_id = operation_id
        row_id = str(uuid.uuid4())
        offset = _new_offset()
        raw_data = _load_faktura_event(fixture_name, inn=inn, operation_id=operation_id, offset=offset)

        _cleanup_case(
            dbo_db_session,
            core_db_session,
            front_db_session,
            inn=inn,
            transaction_id=transaction_id,
            operation_id=operation_id,
        )
        _insert_faktura_operation(
            dbo_db_session,
            row_id=row_id,
            inn=inn,
            transaction_id=transaction_id,
            offset=offset,
            raw_data=raw_data,
        )

        try:
            core_operation = _wait_for(
                lambda: _fetch_core_operation(core_db_session, inn=inn, operation_id=operation_id),
            )
            dbo_status = _fetch_dbo_status(dbo_db_session, inn, transaction_id)
            assert core_operation is not None, (
                f"Faktura operation was not saved to ausn-core.operations; case={case_id}, dbo_status={dbo_status}"
            )
            assert core_operation["currency_code"] == "RUB"
            assert core_operation["foreign_currency_amount"] is None
            assert core_operation["exchange_rate"] is None

            front_operation = _wait_for(
                lambda: _fetch_front_operation(front_db_session, inn=inn, operation_id=operation_id),
            )
            assert front_operation is not None, (
                "Faktura operation was not saved to front-module.operations; "
                f"case={case_id}, core_operation={core_operation}"
            )
            assert front_operation["currency_code"] == "RUB"
            assert front_operation["foreign_currency_amount"] is None
            assert front_operation["exchange_rate"] is None
        finally:
            _cleanup_case(
                dbo_db_session,
                core_db_session,
                front_db_session,
                inn=inn,
                transaction_id=transaction_id,
                operation_id=operation_id,
            )
