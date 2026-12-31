"""Фильтрация операций по периоду АУСН и взаимодействие с категоризатором."""

from __future__ import annotations

import base64
import json
import time
import uuid
from collections.abc import Callable
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date
from typing import Any

import allure
import pytest
from sqlalchemy import text

from src.clients.api import HttpClient
from src.clients.database import DatabaseSession
from src.clients.kafka import KafkaCategorizerClient
from src.config.settings import settings


OPERATION_IN = "operation-categorizer.operation-in"
CATEGORIZED_OUT = "operation-categorizer.operation-out"
pytestmark = [pytest.mark.kafka, pytest.mark.integration]


@dataclass(frozen=True)
class OperationCase:
    inn: str
    taxpayer_id: str
    trace_ids: list[str]
    operation_ids: list[str]
    side_accounts: list[str]


def _unique_inn() -> str:
    return f"78{uuid.uuid4().int % 10**10:010d}"


@pytest.fixture
def operation_case(front_db_session: DatabaseSession) -> Iterator[OperationCase]:
    case = OperationCase(_unique_inn(), str(uuid.uuid4()), [], [], [])
    with front_db_session.session() as session:
        session.execute(
            text(
                """
                INSERT INTO taxpayers (
                    id, inn, status, is_client_with_account, was_client_of_this_partner,
                    ausn_periods, created_at, updated_at
                ) VALUES (
                    CAST(:id AS uuid), :inn, 'IS_IN_AUSN', true, false,
                    '[{"actualStartDate":"2026-06-01","actualEndDate":"2026-08-31"}]', NOW(), NOW()
                )
                """
            ),
            {"id": case.taxpayer_id, "inn": case.inn},
        )
        session.commit()
    try:
        yield case
    finally:
        with front_db_session.session() as session:
            operation_rows = session.execute(
                text(
                    """
                    SELECT id, payer_id, recipient_id FROM operations
                    WHERE taxpayer_id = CAST(:taxpayer_id AS uuid)
                       OR trace_id = ANY(CAST(:traces AS text[]))
                    FOR UPDATE
                    """
                ),
                {"taxpayer_id": case.taxpayer_id, "traces": case.trace_ids},
            ).all()
            db_operation_ids = [str(row.id) for row in operation_rows]
            side_ids = [
                str(side_id) for row in operation_rows for side_id in (row.payer_id, row.recipient_id) if side_id
            ]
            session.execute(
                text(
                    """
                    DELETE FROM specific_item WHERE markup_item_id IN (
                        SELECT id FROM markup_items WHERE operation_id = ANY(CAST(:ids AS uuid[]))
                    )
                    """
                ),
                {"ids": db_operation_ids},
            )
            session.execute(
                text("DELETE FROM markup_items WHERE operation_id = ANY(CAST(:ids AS uuid[]))"),
                {"ids": db_operation_ids},
            )
            session.execute(
                text("DELETE FROM categorized_buffer_operation WHERE trace_id = ANY(CAST(:traces AS text[]))"),
                {"traces": case.trace_ids},
            )
            session.execute(
                text("DELETE FROM operations WHERE id = ANY(CAST(:ids AS uuid[]))"),
                {"ids": db_operation_ids},
            )
            session.execute(
                text(
                    """
                    DELETE FROM operation_side
                    WHERE id = ANY(CAST(:ids AS uuid[]))
                      AND account = ANY(CAST(:accounts AS text[]))
                    """
                ),
                {"ids": side_ids, "accounts": case.side_accounts},
            )
            session.execute(
                text("DELETE FROM ignored_operations WHERE inn = :inn OR trace_id = ANY(CAST(:traces AS text[]))"),
                {"inn": case.inn, "traces": case.trace_ids},
            )
            session.execute(
                text("DELETE FROM taxpayers WHERE id = CAST(:id AS uuid) AND inn = :inn"),
                {"id": case.taxpayer_id, "inn": case.inn},
            )
            session.commit()


def _operation_message(
    case: OperationCase,
    direction: str,
    charge_date: str,
    draw_date: str,
) -> tuple[dict[str, Any], str, str]:
    operation_id = f"qa-operation-{uuid.uuid4()}"
    trace_id = f"qa-trace-{uuid.uuid4()}"
    old_trace_id = f"qa-old-{uuid.uuid4()}"
    case.trace_ids.extend([trace_id, old_trace_id])
    case.operation_ids.append(operation_id)
    unique_digits = f"{uuid.uuid4().int % 10**12:012d}"
    payer_account = f"40702810{unique_digits}"
    recipient_account = f"40802810{unique_digits}"
    case.side_accounts.extend([payer_account, recipient_account])
    body: dict[str, Any] = {
        "id": operation_id,
        "traceId": old_trace_id,
        "inn": case.inn,
        "amount": 101.01,
        "docNo": operation_id,
        "currencyCode": "RUB",
        "accountNumber": "40802810000000000001",
        "operationType": "17",
        "cashFlowDirection": direction,
        "categorySource": "ACCOUNTING",
        "operationIdempotencyKey": trace_id,
        "operationDocId": operation_id,
        "paymentPurpose": "Проверка периода АУСН",
        "payer": {
            "name": "Плательщик",
            "inn": f"77{unique_digits[:8]}",
            "account": payer_account,
            "corAccount": "30101810400000000225",
            "bic": "044525225",
            "kpp": "770101001",
            "bankName": "Банк плательщика",
        },
        "recipient": {
            "name": "Получатель",
            "inn": f"78{unique_digits[:8]}",
            "account": recipient_account,
            "corAccount": "30101810400000000226",
            "bic": "044525226",
            "kpp": "770000014",
            "bankName": "Банк получателя",
        },
    }
    body["chargeDate"] = charge_date
    body["drawDate"] = draw_date
    return {"type": "OPERATION", "body": body}, trace_id, old_trace_id


def _categorized_message(
    operation_id: str,
    operation_trace_id: str,
    idempotency_key: str | None,
    old_key: str | None = None,
) -> dict[str, Any]:
    return {
        "type": "CATEGORIZED_OPERATION",
        "body": {
            "operationTraceId": operation_id,
            "operationId": operation_trace_id,
            "statusCode": "IN_PROGRESS",
            "statusMessage": None,
            "categorySource": "ACCOUNTING",
            "markupItems": [{"taxBaseCode": "3", "taxBaseAmount": 101.01}],
            "operationIdempotencyKey": idempotency_key,
            "operationIdempotencyKeyOld": old_key,
            "operationDocId": operation_id,
            "amount": 101.01,
            "drawDate": "2026-07-15",
            "chargeDate": "2026-07-15",
        },
    }


def _state(db: DatabaseSession, case: OperationCase, trace_id: str) -> dict[str, int]:
    with db.session() as session:
        return {
            "operations": session.execute(
                text("SELECT COUNT(*) FROM operations WHERE trace_id = :trace"), {"trace": trace_id}
            ).scalar_one(),
            "ignored": session.execute(
                text("SELECT COUNT(*) FROM ignored_operations WHERE trace_id = :trace"), {"trace": trace_id}
            ).scalar_one(),
            "buffer": session.execute(
                text("SELECT COUNT(*) FROM categorized_buffer_operation WHERE trace_id = :trace"), {"trace": trace_id}
            ).scalar_one(),
            "sides": session.execute(
                text(
                    "SELECT COUNT(*) FROM operation_side s JOIN operations o ON s.id IN (o.payer_id, o.recipient_id) WHERE o.taxpayer_id = CAST(:id AS uuid) AND o.trace_id = :trace"
                ),
                {"id": case.taxpayer_id, "trace": trace_id},
            ).scalar_one(),
        }


def _buffer_ids(db: DatabaseSession, trace_id: str) -> set[str]:
    with db.session() as session:
        rows = session.execute(
            text("SELECT id FROM categorized_buffer_operation WHERE trace_id = :trace"),
            {"trace": trace_id},
        ).scalars()
        return {str(value) for value in rows}


def _buffer_keys(db: DatabaseSession, keys: set[str]) -> set[str]:
    with db.session() as session:
        rows = session.execute(
            text("SELECT trace_id FROM categorized_buffer_operation WHERE trace_id = ANY(CAST(:keys AS text[]))"),
            {"keys": list(keys)},
        ).scalars()
        return {str(value) for value in rows}


def _ignored_row(db: DatabaseSession, trace_id: str) -> dict[str, Any] | None:
    with db.session() as session:
        row = (
            session.execute(
                text(
                    """
                SELECT trace_id, trace_id_old, operation_id, inn, operation_date, reason
                FROM ignored_operations WHERE trace_id = :trace
                """
                ),
                {"trace": trace_id},
            )
            .mappings()
            .one_or_none()
        )
    return dict(row) if row else None


def _enrichment_state(db: DatabaseSession, trace_id: str) -> dict[str, Any]:
    with db.session() as session:
        row = (
            session.execute(
                text(
                    """
                SELECT o.status, o.category_source,
                       COUNT(DISTINCT m.id) AS markup_count,
                       COUNT(DISTINCT s.id) AS specific_count
                FROM operations o
                LEFT JOIN markup_items m ON m.operation_id = o.id
                LEFT JOIN specific_item s ON s.markup_item_id = m.id
                WHERE o.trace_id = :trace
                GROUP BY o.status, o.category_source
                """
                ),
                {"trace": trace_id},
            )
            .mappings()
            .one()
        )
    return dict(row)


def _wait(
    probe: Callable[[], Any], predicate: Callable[[Any], bool], *, timeout: float = 35, interval: float = 1
) -> Any:
    deadline = time.monotonic() + timeout
    last: Any = None
    while time.monotonic() < deadline:
        last = probe()
        if predicate(last):
            return last
        time.sleep(interval)
    pytest.fail(f"Состояние не достигнуто за {timeout} с; последнее значение: {last!r}")


@allure.feature("Operations")
@allure.story("AUSN applicability period filtering")
@pytest.mark.parametrize(
    ("direction", "charge_date", "draw_date", "ignored"),
    [
        pytest.param("INCOMING", "2026-05-31", "2026-07-15", True, id="incoming-before-period"),
        pytest.param("INCOMING", "2026-06-01", "2026-05-31", False, id="incoming-start-boundary"),
        pytest.param("INCOMING", "2026-08-31", "2026-09-01", False, id="incoming-end-boundary"),
        pytest.param("INCOMING", "2026-09-01", "2026-07-15", True, id="incoming-after-period"),
        pytest.param("OUTGOING", "2026-07-15", "2026-05-31", True, id="outgoing-before-period"),
        pytest.param("OUTGOING", "2026-05-31", "2026-06-01", False, id="outgoing-start-boundary"),
        pytest.param("OUTGOING", "2026-09-01", "2026-08-31", False, id="outgoing-end-boundary"),
        pytest.param("OUTGOING", "2026-07-15", "2026-09-01", True, id="outgoing-after-period"),
    ],
)
def test_source_operation_is_filtered_by_ausn_period(
    kafka_client: KafkaCategorizerClient,
    front_db_session: DatabaseSession,
    operation_case: OperationCase,
    direction: str,
    charge_date: str,
    draw_date: str,
    ignored: bool,
) -> None:
    message, trace_id, _ = _operation_message(operation_case, direction, charge_date, draw_date)
    kafka_client.send_operation(message, topic=OPERATION_IN)

    state = _wait(
        lambda: _state(front_db_session, operation_case, trace_id),
        lambda value: value["ignored"] == 1 if ignored else value["operations"] == 1,
    )
    if ignored:
        assert state == {"operations": 0, "ignored": 1, "buffer": 0, "sides": 0}
        assert _ignored_row(front_db_session, trace_id) == {
            "trace_id": trace_id,
            "trace_id_old": message["body"]["id"],
            "operation_id": message["body"]["operationDocId"],
            "inn": operation_case.inn,
            "operation_date": date.fromisoformat(charge_date if direction == "INCOMING" else draw_date),
            "reason": "Дата операции не входит в период применения АУСН.",
        }
    else:
        assert state["operations"] == 1
        assert state["ignored"] == 0
        assert state["sides"] == 2


@allure.feature("Operations")
@allure.story("Categorizer result correlation with ignored operations")
@pytest.mark.parametrize("correlation", ["idempotency", "old", "legacy"])
def test_late_categorizer_result_for_ignored_operation_is_not_buffered(
    kafka_client: KafkaCategorizerClient,
    front_db_session: DatabaseSession,
    operation_case: OperationCase,
    correlation: str,
) -> None:
    source, trace_id, old_trace_id = _operation_message(operation_case, "INCOMING", "2026-05-31", "2026-07-15")
    kafka_client.send_operation(source, topic=OPERATION_IN)
    _wait(lambda: _state(front_db_session, operation_case, trace_id), lambda value: value["ignored"] == 1)
    operation_id = source["body"]["operationDocId"]
    result = {
        "idempotency": _categorized_message(operation_id, old_trace_id, trace_id),
        "old": _categorized_message(
            operation_id,
            f"unknown-{uuid.uuid4()}",
            f"unknown-{uuid.uuid4()}",
            operation_id,
        ),
        "legacy": _categorized_message(operation_id, operation_id, None),
    }[correlation]
    possible_buffer_keys = {
        value
        for value in (
            trace_id,
            operation_id,
            result["body"].get("operationIdempotencyKey"),
            result["body"].get("operationIdempotencyKeyOld"),
            result["body"].get("operationTraceId"),
        )
        if isinstance(value, str)
    }
    operation_case.trace_ids.extend(possible_buffer_keys)
    target_partition = 0
    kafka_client.send_operation(result, topic=CATEGORIZED_OUT, partition_id=target_partition)
    barrier_trace = f"qa-barrier-{uuid.uuid4()}"
    operation_case.trace_ids.append(barrier_trace)
    kafka_client.send_operation(
        _categorized_message(f"barrier-{uuid.uuid4()}", f"barrier-old-{uuid.uuid4()}", barrier_trace),
        topic=CATEGORIZED_OUT,
        partition_id=target_partition,
    )
    _wait(lambda: _state(front_db_session, operation_case, barrier_trace), lambda value: value["buffer"] == 1)

    assert _buffer_keys(front_db_session, possible_buffer_keys) == set()


@allure.feature("Operations")
@allure.story("Early categorizer result cleanup")
@pytest.mark.slow
def test_scheduled_job_removes_early_buffer_for_ignored_operation(
    kafka_client: KafkaCategorizerClient,
    front_db_session: DatabaseSession,
    operation_case: OperationCase,
) -> None:
    source, trace_id, old_trace_id = _operation_message(operation_case, "OUTGOING", "2026-07-15", "2026-09-01")
    result = _categorized_message(source["body"]["operationDocId"], old_trace_id, trace_id)
    result["body"]["drawDate"] = "2026-09-01"
    result["body"]["chargeDate"] = None
    kafka_client.send_operation(result, topic=CATEGORIZED_OUT)
    _wait(lambda: _state(front_db_session, operation_case, trace_id), lambda value: value["buffer"] == 1)
    kafka_client.send_operation(source, topic=OPERATION_IN)
    _wait(lambda: _state(front_db_session, operation_case, trace_id), lambda value: value["ignored"] == 1)

    _wait(
        lambda: _state(front_db_session, operation_case, trace_id),
        lambda value: value["buffer"] == 0,
        timeout=330,
        interval=5,
    )


@allure.feature("Operations")
@allure.story("Early categorizer result application")
def test_early_categorizer_result_is_applied_to_in_period_operation(
    kafka_client: KafkaCategorizerClient,
    front_db_session: DatabaseSession,
    operation_case: OperationCase,
) -> None:
    source, trace_id, old_trace_id = _operation_message(operation_case, "INCOMING", "2026-07-15", "2026-05-31")
    result = _categorized_message(source["body"]["operationDocId"], old_trace_id, trace_id)
    result["body"]["drawDate"] = "2026-05-31"
    kafka_client.send_operation(result, topic=CATEGORIZED_OUT)
    _wait(lambda: _state(front_db_session, operation_case, trace_id), lambda value: value["buffer"] == 1)
    early_buffer_ids = _buffer_ids(front_db_session, trace_id)
    assert len(early_buffer_ids) == 1
    kafka_client.send_operation(source, topic=OPERATION_IN)

    _wait(
        lambda: (_state(front_db_session, operation_case, trace_id), _buffer_ids(front_db_session, trace_id)),
        lambda value: value[0]["operations"] == 1 and early_buffer_ids.isdisjoint(value[1]),
    )
    state = _state(front_db_session, operation_case, trace_id)
    assert state["ignored"] == 0
    assert _enrichment_state(front_db_session, trace_id) == {
        "status": "IN_PROGRESS",
        "category_source": "ACCOUNTING",
        "markup_count": 1,
        "specific_count": 1,
    }


def _auth_headers(inn: str) -> dict[str, str]:
    encode = lambda value: base64.urlsafe_b64encode(json.dumps(value).encode()).decode().rstrip("=")  # noqa: E731
    token = f"{encode({'alg': 'none'})}.{encode({'inn': inn, 'accountsNumber': '1', 'phone': '+79000000000'})}."
    return {"X-Client-Data": token}


@allure.feature("Operations")
@allure.story("Manual markup within the AUSN period")
def test_in_progress_operation_inside_ausn_period_can_be_manually_marked(
    front_db_session: DatabaseSession,
    operation_case: OperationCase,
) -> None:
    operation_uuid = str(uuid.uuid4())
    trace_id = f"qa-manual-{uuid.uuid4()}"
    operation_case.trace_ids.append(trace_id)
    with front_db_session.session() as session:
        session.execute(
            text(
                """
                INSERT INTO operations (
                    id, trace_id, taxpayer_id, operation_id, amount, category_source,
                    draw_date, account_number, cash_flow_direction, currency_code,
                    status, operation_type, created_at, updated_at
                ) VALUES (
                    CAST(:id AS uuid), :trace, CAST(:taxpayer_id AS uuid), :trace, 100,
                    'ACCOUNTING', '2026-07-15', '40802810000000000001', 'OUTGOING',
                    'RUB', 'IN_PROGRESS', '17', NOW(), NOW()
                )
                """
            ),
            {"id": operation_uuid, "trace": trace_id, "taxpayer_id": operation_case.taxpayer_id},
        )
        session.commit()
    payload = {
        "traceId": trace_id,
        "body": {
            "paymentPurpose": "Ручная разметка",
            "amount": 100,
            "categorySource": "MANUAL",
            "paymentDocument": None,
            "markupItems": [{"taxBaseCode": "3", "categoryCode": "101", "taxBaseAmount": 100}],
            "payer": None,
            "recipient": None,
        },
    }
    with HttpClient(base_url=settings.skb_url) as client:
        response = client.put(
            f"/api/v1/operation/{operation_uuid}", headers=_auth_headers(operation_case.inn), json=payload
        )
    assert response.status_code == 200, response.text
    with front_db_session.session() as session:
        row = session.execute(
            text("SELECT status, category_source FROM operations WHERE id = CAST(:id AS uuid)"),
            {"id": operation_uuid},
        ).one()
    assert tuple(row) == ("IN_PROGRESS", "MANUAL")
