"""Regression tests for Faktura memo-order currency operation mapping."""

import json
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import allure
import pytest
from sqlalchemy import text

from src.clients.database import DatabaseSession


DBO_OPERATIONS_TABLE = "ausn_dbo_integration.faktura_operations"
POLL_TIMEOUT_SECONDS = 180
FRONT_OPERATION_TIMEOUT_SECONDS = 120
CORE_OPERATION_TIMEOUT_SECONDS = 120
POLL_INTERVAL_SECONDS = 5

CONVERSION_DEBIT_ACCOUNT = "40802156300350125646"
CONVERSION_CREDIT_ACCOUNT = "40802398700350125648"
SINGLE_DEBIT_ACCOUNT = "40802810500000017632"
SINGLE_CREDIT_ACCOUNT = "47408810100350023432"


@dataclass(frozen=True)
class FakturaCurrencyCase:
    """Synthetic identifiers for one PKAUSN-1807 end-to-end case."""

    inn: str
    taxpayer_id: str
    conversion_doc_id: str
    single_doc_id: str
    conversion_incoming_key: str
    conversion_outgoing_key: str
    single_key: str

    @property
    def expected_keys(self) -> tuple[str, str, str]:
        return (
            self.conversion_incoming_key,
            self.conversion_outgoing_key,
            self.single_key,
        )

    @property
    def source_doc_ids(self) -> tuple[str, str]:
        return self.conversion_doc_id, self.single_doc_id

    @property
    def cleanup_ids(self) -> tuple[str, ...]:
        return (
            self.conversion_doc_id,
            self.single_doc_id,
            self.conversion_incoming_key,
            self.conversion_outgoing_key,
            self.single_key,
            f"{self.inn}_{self.conversion_doc_id}",
            f"{self.inn}_{self.single_doc_id}",
        )


def _fetch_all(
    db_session: DatabaseSession,
    query: str,
    params: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    with db_session.session() as session:
        rows = session.execute(text(query), params or {}).mappings().all()
    return [dict(row) for row in rows]


def _fetch_one(
    db_session: DatabaseSession,
    query: str,
    params: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    with db_session.session() as session:
        row = session.execute(text(query), params or {}).mappings().first()
    return dict(row) if row else None


def _execute(
    db_session: DatabaseSession,
    query: str,
    params: dict[str, Any] | None = None,
) -> None:
    with db_session.session() as session:
        session.execute(text(query), params or {})
        session.commit()


def _money(value: Any) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"))


def _json_dict(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        return json.loads(value)
    raise TypeError(f"Unsupported JSON value type: {type(value)!r}")


def _wait_until(
    fetch: Callable[[], Any],
    predicate: Callable[[Any], bool],
    *,
    timeout_seconds: int,
    interval_seconds: int,
    description: str,
) -> Any:
    deadline = time.monotonic() + timeout_seconds
    last_value: Any = None
    while time.monotonic() < deadline:
        last_value = fetch()
        if predicate(last_value):
            return last_value
        time.sleep(interval_seconds)
    pytest.fail(f"{description} did not complete in {timeout_seconds}s. Last state: {last_value!r}")


def _make_case() -> FakturaCurrencyCase:
    suffix = uuid.uuid4().hex[:10]
    inn = f"79{uuid.uuid4().int % 10_000_000_000:010d}"
    conversion_doc_id = f"qa1807-conv-{suffix}"
    single_doc_id = f"qa1807-single-{suffix}"
    return FakturaCurrencyCase(
        inn=inn,
        taxpayer_id=str(uuid.uuid4()),
        conversion_doc_id=conversion_doc_id,
        single_doc_id=single_doc_id,
        conversion_incoming_key=f"{inn}_{conversion_doc_id}_0",
        conversion_outgoing_key=f"{inn}_{conversion_doc_id}_1",
        single_key=f"{inn}_{single_doc_id}_1",
    )


def _faktura_memo_event(
    *,
    inn: str,
    operation_id: str,
    conversion: bool,
    offset: int,
) -> dict[str, Any]:
    if conversion:
        debit_currency = "CNY"
        credit_currency = "KZT"
        amount_value = "500.00"
        credit_amount_value = "3500.00"
        national_amount = "5403.00"
        debit_account = {
            "account-name": "QA Norvik Debit",
            "account-number": CONVERSION_DEBIT_ACCOUNT,
            "amount": "5403.00",
            "currency-amount": "500.00",
            "for-exchange-rate-difference": False,
        }
        credit_account = {
            "account-name": "QA Norvik Credit",
            "account-number": CONVERSION_CREDIT_ACCOUNT,
            "amount": "527.01",
            "currency-amount": "3500.00",
            "for-exchange-rate-difference": False,
        }
        turnover_debit = {
            "value": "500.00",
            "turnover-national": {"value": "5403.00", "currency": "RUB"},
        }
        turnover_credit = {
            "value": "3500.00",
            "turnover-national": {"value": "527.01", "currency": "RUB"},
        }
        payment_info = "QA PKAUSN-1807 currency conversion CNY to KZT"
    else:
        debit_currency = "RUB"
        credit_currency = "RUB"
        amount_value = "75000.00"
        credit_amount_value = "75000.00"
        national_amount = "75000.00"
        debit_account = {
            "account-name": "QA Norvik Payer",
            "account-number": SINGLE_DEBIT_ACCOUNT,
            "amount": "75000.00",
            "currency-amount": None,
            "for-exchange-rate-difference": False,
        }
        credit_account = {
            "account-name": "",
            "account-number": SINGLE_CREDIT_ACCOUNT,
            "amount": "75000.00",
            "currency-amount": None,
            "for-exchange-rate-difference": False,
        }
        turnover_debit = {
            "value": "75000.00",
            "turnover-national": {"value": "75000.00", "currency": "RUB"},
        }
        turnover_credit = None
        payment_info = "QA PKAUSN-1807 same-currency memo-order without conversion"

    return {
        "bank-bic": "044525999",
        "client-inn": inn,
        "offset": offset,
        "status": "NEW",
        "operation": {
            "id": operation_id,
            "date": "2026-06-30",
            "doc-number": f"QA-{operation_id}",
            "operation-type": "09",
            "payment-info": payment_info,
            "saldo-incoming": None,
            "saldo-outgoing": None,
            "turnover-credit": turnover_credit,
            "turnover-debit": turnover_debit,
            "appendix": {
                "bank-order": None,
                "cash-document": None,
                "cashless-document": None,
                "payment-order": None,
                "memo-order": {
                    "amount": {
                        "value": amount_value,
                        "currency": debit_currency,
                        "purpose-code": None,
                        "amount-credit": {
                            "value": credit_amount_value,
                            "currency": credit_currency,
                        },
                        "amount-national": {"value": national_amount},
                    },
                    "operation-type": "09",
                    "bank": {
                        "account-number": "30101810400000000999",
                        "bic": "044525999",
                        "name": "QA Norvik Bank",
                        "inn": "7700000000",
                    },
                    "payment-info": payment_info,
                    "memo-order-credit": {"memo-order-account": [credit_account]},
                    "memo-order-debit": {"memo-order-account": [debit_account]},
                },
            },
            "swift-message": {"exchange-rate": "10.806"} if conversion else None,
        },
    }


def _next_dbo_offset(dbo_db_session: DatabaseSession) -> int:
    # The schema-qualified table name is a module constant, never runtime input.
    query = f'SELECT COALESCE(MAX("offset"), 0) + 1 AS next_offset FROM {DBO_OPERATIONS_TABLE}'  # noqa: S608
    row = _fetch_one(
        dbo_db_session,
        query,
    )
    if row is None:
        pytest.fail("Cannot calculate next Faktura operation offset")
    return int(row["next_offset"])


def _insert_front_taxpayer(front_db_session: DatabaseSession, case: FakturaCurrencyCase) -> None:
    _execute(
        front_db_session,
        """
        INSERT INTO taxpayers (
            id,
            inn,
            created_at,
            updated_at,
            is_client_with_account,
            was_client_of_this_partner,
            contact_person_info_update_status
        )
        VALUES (
            CAST(:taxpayer_id AS uuid),
            :inn,
            NOW(),
            NOW(),
            true,
            true,
            'CONFIRMED'
        )
        ON CONFLICT (inn) DO NOTHING;
        """,
        {"taxpayer_id": case.taxpayer_id, "inn": case.inn},
    )


def _insert_dbo_operations(dbo_db_session: DatabaseSession, case: FakturaCurrencyCase) -> None:
    first_offset = _next_dbo_offset(dbo_db_session)
    conversion_raw_data = json.dumps(
        [
            _faktura_memo_event(
                inn=case.inn,
                operation_id=case.conversion_doc_id,
                conversion=True,
                offset=first_offset,
            )
        ],
        ensure_ascii=False,
    )
    single_raw_data = json.dumps(
        [
            _faktura_memo_event(
                inn=case.inn,
                operation_id=case.single_doc_id,
                conversion=False,
                offset=first_offset + 1,
            )
        ],
        ensure_ascii=False,
    )
    # The interpolated table name is the fixed module constant above.
    query = f"""
        INSERT INTO {DBO_OPERATIONS_TABLE} (
            id,
            inn,
            transaction_id,
            "offset",
            raw_data,
            core_sync_status,
            dbo_status,
            created_at,
            updated_at
        )
        VALUES
        (
            CAST(:conversion_id AS uuid),
            :inn,
            :conversion_doc_id,
            :conversion_offset,
            CAST(:conversion_raw_data AS jsonb),
            'PENDING',
            'NEW',
            NOW(),
            NOW()
        ),
        (
            CAST(:single_id AS uuid),
            :inn,
            :single_doc_id,
            :single_offset,
            CAST(:single_raw_data AS jsonb),
            'PENDING',
            'NEW',
            NOW(),
            NOW()
        );
        """  # noqa: S608
    _execute(
        dbo_db_session,
        query,
        {
            "conversion_id": str(uuid.uuid4()),
            "single_id": str(uuid.uuid4()),
            "inn": case.inn,
            "conversion_doc_id": case.conversion_doc_id,
            "single_doc_id": case.single_doc_id,
            "conversion_offset": first_offset,
            "single_offset": first_offset + 1,
            "conversion_raw_data": conversion_raw_data,
            "single_raw_data": single_raw_data,
        },
    )


def _cleanup_case(
    dbo_db_session: DatabaseSession,
    front_db_session: DatabaseSession,
    core_db_session: DatabaseSession,
    case: FakturaCurrencyCase,
) -> None:
    params = {
        "inn": case.inn,
        "taxpayer_id": case.taxpayer_id,
        "doc_id_1": case.conversion_doc_id,
        "doc_id_2": case.single_doc_id,
        "key_1": case.conversion_incoming_key,
        "key_2": case.conversion_outgoing_key,
        "key_3": case.single_key,
        "old_key_1": f"{case.inn}_{case.conversion_doc_id}",
        "old_key_2": f"{case.inn}_{case.single_doc_id}",
    }

    # The interpolated table name is the fixed module constant above.
    dbo_cleanup_query = f"""
        DELETE FROM {DBO_OPERATIONS_TABLE}
        WHERE inn = :inn
          AND transaction_id IN (:doc_id_1, :doc_id_2);
        """  # noqa: S608
    _execute(
        dbo_db_session,
        dbo_cleanup_query,
        params,
    )
    _execute(
        front_db_session,
        """
        DELETE FROM specific_item
        WHERE markup_item_id IN (
            SELECT mi.id
            FROM markup_items mi
            JOIN operations o ON o.id = mi.operation_id
            WHERE o.trace_id IN (:key_1, :key_2, :key_3)
        );
        DELETE FROM markup_items
        WHERE operation_id IN (
            SELECT id FROM operations WHERE trace_id IN (:key_1, :key_2, :key_3)
        );
        DELETE FROM operations_to_reprocess
        WHERE operation_id IN (
            SELECT id FROM operations WHERE trace_id IN (:key_1, :key_2, :key_3)
        );
        DELETE FROM categorized_buffer_operation
        WHERE trace_id IN (:key_1, :key_2, :key_3);
        DELETE FROM operations
        WHERE trace_id IN (:key_1, :key_2, :key_3);
        DELETE FROM operation_side os
        WHERE os.inn = :inn
          AND NOT EXISTS (
              SELECT 1
              FROM operations o
              WHERE o.payer_id = os.id OR o.recipient_id = os.id
          );
        DELETE FROM taxpayers
        WHERE inn = :inn AND id = CAST(:taxpayer_id AS uuid);
        """,
        params,
    )
    _execute(
        core_db_session,
        """
        DELETE FROM operations_history
        WHERE inn = :inn
          AND operation_id IN (:doc_id_1, :doc_id_2, :key_1, :key_2, :key_3, :old_key_1, :old_key_2);
        DELETE FROM operations_cancel
        WHERE inn = :inn
          AND document_id IN (:doc_id_1, :doc_id_2, :key_1, :key_2, :key_3, :old_key_1, :old_key_2);
        DELETE FROM operations
        WHERE inn = :inn
          AND (
              id IN (:doc_id_1, :doc_id_2, :key_1, :key_2, :key_3, :old_key_1, :old_key_2)
              OR data ->> 'id' IN (:doc_id_1, :doc_id_2, :key_1, :key_2, :key_3, :old_key_1, :old_key_2)
              OR data ->> 'traceId' IN (:doc_id_1, :doc_id_2, :key_1, :key_2, :key_3, :old_key_1, :old_key_2)
              OR data ->> 'operationIdempotencyKey' IN (:key_1, :key_2, :key_3)
          );
        """,
        params,
    )


def _prepare_case(
    dbo_db_session: DatabaseSession,
    front_db_session: DatabaseSession,
) -> FakturaCurrencyCase:
    case = _make_case()
    _insert_front_taxpayer(front_db_session, case)
    _insert_dbo_operations(dbo_db_session, case)
    return case


def _wait_for_dbo_sent(
    dbo_db_session: DatabaseSession,
    case: FakturaCurrencyCase,
) -> list[dict[str, Any]]:
    def fetch() -> list[dict[str, Any]]:
        # The interpolated table name is the fixed module constant above.
        query = f"""
            SELECT transaction_id, core_sync_status, error_message
            FROM {DBO_OPERATIONS_TABLE}
            WHERE inn = :inn
              AND transaction_id IN (:doc_id_1, :doc_id_2)
            ORDER BY transaction_id
            """  # noqa: S608
        return _fetch_all(
            dbo_db_session,
            query,
            {
                "inn": case.inn,
                "doc_id_1": case.conversion_doc_id,
                "doc_id_2": case.single_doc_id,
            },
        )

    def is_sent(rows: list[dict[str, Any]]) -> bool:
        if len(rows) != 2:
            return False
        errored = [row for row in rows if row["core_sync_status"] == "ERROR"]
        if errored:
            pytest.fail(f"Faktura DBO rows were not published: {errored!r}")
        return all(row["core_sync_status"] == "SENT" for row in rows)

    return _wait_until(
        fetch,
        is_sent,
        timeout_seconds=POLL_TIMEOUT_SECONDS,
        interval_seconds=POLL_INTERVAL_SECONDS,
        description="Faktura DBO rows publishing",
    )


def _wait_for_front_operations(
    front_db_session: DatabaseSession,
    case: FakturaCurrencyCase,
) -> dict[str, dict[str, Any]]:
    def fetch() -> list[dict[str, Any]]:
        return _fetch_all(
            front_db_session,
            """
            SELECT
                o.trace_id,
                o.operation_id,
                o.amount,
                o.currency_code,
                o.foreign_currency_amount,
                o.cash_flow_direction,
                o.account_number,
                o.operation_type,
                o.payment_purpose,
                payer.name AS payer_name,
                payer.account AS payer_account,
                recipient.name AS recipient_name,
                recipient.account AS recipient_account
            FROM operations o
            LEFT JOIN operation_side payer ON payer.id = o.payer_id
            LEFT JOIN operation_side recipient ON recipient.id = o.recipient_id
            WHERE o.trace_id IN (:key_1, :key_2, :key_3)
            """,
            {
                "key_1": case.conversion_incoming_key,
                "key_2": case.conversion_outgoing_key,
                "key_3": case.single_key,
            },
        )

    rows = _wait_until(
        fetch,
        lambda value: len(value) == len(case.expected_keys),
        timeout_seconds=FRONT_OPERATION_TIMEOUT_SECONDS,
        interval_seconds=POLL_INTERVAL_SECONDS,
        description="front-module operations creation",
    )
    return {row["trace_id"]: row for row in rows}


def _core_row_key(row: dict[str, Any], expected_keys: tuple[str, ...]) -> str:
    data = _json_dict(row["data"])
    candidates = (
        data.get("operationIdempotencyKey"),
        row.get("id"),
        data.get("traceId"),
        data.get("id"),
    )
    for candidate in candidates:
        if candidate in expected_keys:
            return str(candidate)
    return str(row["id"])


def _wait_for_core_operations(
    core_db_session: DatabaseSession,
    case: FakturaCurrencyCase,
) -> dict[str, dict[str, Any]]:
    def fetch() -> list[dict[str, Any]]:
        return _fetch_all(
            core_db_session,
            """
            SELECT id, inn, data
            FROM operations
            WHERE inn = :inn
              AND (
                  id IN (:key_1, :key_2, :key_3)
                  OR data ->> 'id' IN (:key_1, :key_2, :key_3)
                  OR data ->> 'traceId' IN (:key_1, :key_2, :key_3)
                  OR data ->> 'operationIdempotencyKey' IN (:key_1, :key_2, :key_3)
              )
            """,
            {
                "inn": case.inn,
                "key_1": case.conversion_incoming_key,
                "key_2": case.conversion_outgoing_key,
                "key_3": case.single_key,
            },
        )

    expected_keys = case.expected_keys

    def has_expected_rows(rows: list[dict[str, Any]]) -> bool:
        keys = {_core_row_key(row, expected_keys) for row in rows}
        return set(expected_keys).issubset(keys)

    rows = _wait_until(
        fetch,
        has_expected_rows,
        timeout_seconds=CORE_OPERATION_TIMEOUT_SECONDS,
        interval_seconds=POLL_INTERVAL_SECONDS,
        description="ausn-core operations creation with new idempotency keys",
    )
    return {_core_row_key(row, expected_keys): row for row in rows}


def _assert_front_operation(
    row: dict[str, Any],
    *,
    operation_id: str,
    amount: str,
    currency: str,
    foreign_amount: str | None,
    cash_flow_direction: str,
    account_number: str,
) -> None:
    assert row["operation_id"] == operation_id
    assert _money(row["amount"]) == Decimal(amount)
    assert row["currency_code"] == currency
    assert row["cash_flow_direction"] == cash_flow_direction
    assert row["account_number"] == account_number
    if foreign_amount is None:
        assert row["foreign_currency_amount"] is None
    else:
        assert _money(row["foreign_currency_amount"]) == Decimal(foreign_amount)


def _assert_core_operation(
    row: dict[str, Any],
    *,
    amount: str,
    currency: str,
    foreign_amount: str | None,
    account_number: str,
    incoming: bool,
) -> None:
    data = _json_dict(row["data"])
    assert _money(data["amount"]) == Decimal(amount)
    assert data["currencyCode"] == currency
    assert data["accountNumber"] == account_number
    if foreign_amount is None:
        assert data.get("foreignCurrencyAmount") is None
    else:
        assert _money(data["foreignCurrencyAmount"]) == Decimal(foreign_amount)
    if incoming:
        assert data.get("chargeDate") is not None
        assert data.get("drawDate") is None
    else:
        assert data.get("drawDate") is not None
        assert data.get("chargeDate") is None


@allure.feature("DBO Integration - Faktura Operations")
@allure.story("PKAUSN-1807 - Norvik memo-order currency conversion split")
@pytest.mark.integration
@pytest.mark.pkausn_1807
class TestFakturaCurrencyOperations:
    @allure.title("TC-1807-01/02: conversion is split and same-currency memo-order stays single")
    def test_faktura_memo_order_currency_conversion_split_and_same_currency_single(
        self,
        dbo_integration_db_session: DatabaseSession,
        front_db_session: DatabaseSession,
        core_db_session: DatabaseSession,
    ) -> None:
        case = _prepare_case(dbo_integration_db_session, front_db_session)
        try:
            with allure.step("Wait until dbo-integration publishes both Faktura rows"):
                _wait_for_dbo_sent(dbo_integration_db_session, case)

            with allure.step("Check front-module operations contract"):
                front_rows = _wait_for_front_operations(front_db_session, case)
                assert set(front_rows) == set(case.expected_keys)

                _assert_front_operation(
                    front_rows[case.conversion_incoming_key],
                    operation_id=case.conversion_doc_id,
                    amount="527.01",
                    currency="KZT",
                    foreign_amount="3500.00",
                    cash_flow_direction="INCOMING",
                    account_number=CONVERSION_CREDIT_ACCOUNT,
                )
                _assert_front_operation(
                    front_rows[case.conversion_outgoing_key],
                    operation_id=case.conversion_doc_id,
                    amount="5403.00",
                    currency="CNY",
                    foreign_amount="500.00",
                    cash_flow_direction="OUTGOING",
                    account_number=CONVERSION_DEBIT_ACCOUNT,
                )
                _assert_front_operation(
                    front_rows[case.single_key],
                    operation_id=case.single_doc_id,
                    amount="75000.00",
                    currency="RUB",
                    foreign_amount=None,
                    cash_flow_direction="OUTGOING",
                    account_number=SINGLE_DEBIT_ACCOUNT,
                )
                assert front_rows[case.single_key]["recipient_name"] == "-"
                assert front_rows[case.single_key]["recipient_account"] == SINGLE_CREDIT_ACCOUNT

            with allure.step("Check ausn-core operations contract"):
                core_rows = _wait_for_core_operations(core_db_session, case)
                assert set(case.expected_keys).issubset(core_rows)

                _assert_core_operation(
                    core_rows[case.conversion_incoming_key],
                    amount="527.01",
                    currency="KZT",
                    foreign_amount="3500.00",
                    incoming=True,
                    account_number=CONVERSION_CREDIT_ACCOUNT,
                )
                _assert_core_operation(
                    core_rows[case.conversion_outgoing_key],
                    amount="5403.00",
                    currency="CNY",
                    foreign_amount="500.00",
                    incoming=False,
                    account_number=CONVERSION_DEBIT_ACCOUNT,
                )
                _assert_core_operation(
                    core_rows[case.single_key],
                    amount="75000.00",
                    currency="RUB",
                    foreign_amount=None,
                    incoming=False,
                    account_number=SINGLE_DEBIT_ACCOUNT,
                )
                single_core_data = _json_dict(core_rows[case.single_key]["data"])
                assert single_core_data["recipient"] == "-"
                assert single_core_data["recipientAccount"] == SINGLE_CREDIT_ACCOUNT
        finally:
            _cleanup_case(dbo_integration_db_session, front_db_session, core_db_session, case)
