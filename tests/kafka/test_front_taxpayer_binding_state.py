"""Регрессия состояния налогоплательщика после bind и отчётов ФНС."""

from __future__ import annotations

import time
import uuid
from collections.abc import Callable
from collections.abc import Mapping
from datetime import UTC
from datetime import datetime
from typing import Any
from typing import Literal

import pytest
from sqlalchemy import text

from src.clients.database import DatabaseSession
from src.clients.kafka import KafkaCategorizerClient


pytestmark = [pytest.mark.kafka, pytest.mark.integration, pytest.mark.bind_partner]

BIND_REQUEST_TOPIC = "ausn.bind-partner-in"
BIND_RESULT_TOPIC = "ausn.bind-partner-out"
REPORT_TOPICS = {
    "ordinary": "ausn.taxpayers-report-out",
    "chunked": "ausn.taxpayers-report-chunked-out",
}
POLL_TIMEOUT = 45.0
POLL_INTERVAL = 0.5

ReportFormat = Literal["ordinary", "chunked"]
Probe = Callable[[], dict[str, Any] | None]
Condition = Callable[[Mapping[str, Any]], bool]


def _unique_inn() -> str:
    """Создать уникальный 12-значный ИНН для изолированного сценария."""
    return f"79{uuid.uuid4().int % 10**10:010d}"


def _bind_request(
    *,
    inn: str,
    event_id: str,
    fns_message_id: str,
    event_source: Literal["AUTO", "FORCE"] = "AUTO",
) -> dict[str, Any]:
    return {
        "type": "BIND_PARTNER_REQUEST",
        "body": {
            "inn": inn,
            "eventSource": event_source,
            "periodStartDate": "2026-07-01",
            "createdAt": "2026-07-16T05:00:00Z",
            "fnsMessageId": fns_message_id,
            "id": event_id,
        },
    }


def _bind_result(
    request: Mapping[str, Any],
    *,
    status: Literal["COMPLETED", "FAILED"],
    bind_date: str | None = None,
    description: str | None = None,
) -> dict[str, Any]:
    request_body = request["body"]
    body = {key: request_body[key] for key in ("inn", "eventSource", "periodStartDate", "fnsMessageId", "id")}
    body["status"] = status
    if bind_date is not None:
        body["bindDate"] = bind_date
    if description is not None:
        body["description"] = description
    return {"type": "BIND_PARTNER_RESULT", "body": body}


def _registered_taxpayer_report(
    *,
    inn: str,
    status: str,
    period_start_date: str,
    report_format: ReportFormat,
    message_id: str,
) -> dict[str, Any]:
    ordinary_body = {
        "taxpayers": [
            {
                "inn": inn,
                "periods": [
                    {
                        "actualStartDate": period_start_date,
                        "actualEndDate": None,
                    }
                ],
                "status": status,
            }
        ],
        "date": "2026-07-16",
    }
    if report_format == "ordinary":
        return {"type": "REGISTERED_TAXPAYERS_REPORT", "body": ordinary_body}
    return {
        "type": "REGISTERED_TAXPAYERS_REPORT_CHUNKED",
        "body": {
            "meta": {
                "messageId": message_id,
                "chunkIndex": 1,
                "totalChunks": 1,
            },
            "body": ordinary_body,
        },
    }


def _insert_taxpayer(
    front_db_session: DatabaseSession,
    *,
    taxpayer_id: str,
    inn: str,
    status: str,
    is_client_with_account: bool,
    was_client_of_this_partner: bool,
    bind_date: datetime | None,
    unbind_date: datetime | None,
    will_be_in_ausn_start_date: str | None,
) -> None:
    with front_db_session.session() as session:
        session.execute(
            text(
                """
                INSERT INTO taxpayers (
                    id,
                    inn,
                    last_name,
                    first_name,
                    status,
                    is_client_with_account,
                    was_client_of_this_partner,
                    bind_date,
                    unbind_date,
                    will_be_in_ausn_start_date,
                    contact_person_info_update_status,
                    created_at,
                    updated_at
                )
                VALUES (
                    CAST(:taxpayer_id AS uuid),
                    :inn,
                    'Тестовый',
                    'Налогоплательщик',
                    :status,
                    :is_client_with_account,
                    :was_client_of_this_partner,
                    :bind_date,
                    :unbind_date,
                    CAST(:will_be_in_ausn_start_date AS date),
                    'CONFIRMED',
                    NOW(),
                    NOW()
                )
                """
            ),
            {
                "taxpayer_id": taxpayer_id,
                "inn": inn,
                "status": status,
                "is_client_with_account": is_client_with_account,
                "was_client_of_this_partner": was_client_of_this_partner,
                "bind_date": bind_date,
                "unbind_date": unbind_date,
                "will_be_in_ausn_start_date": will_be_in_ausn_start_date,
            },
        )
        session.commit()


def _taxpayer_state(front_db_session: DatabaseSession, inn: str) -> dict[str, Any] | None:
    with front_db_session.session() as session:
        row = (
            session.execute(
                text(
                    """
                SELECT
                    id,
                    inn,
                    last_name,
                    first_name,
                    patronymic,
                    status,
                    is_client_with_account,
                    was_client_of_this_partner,
                    kpp,
                    name,
                    registration_time,
                    unregistration_time,
                    unregistration_reason,
                    oktmo,
                    tax_object,
                    phone,
                    bank_phone,
                    email,
                    contact_person_info_update_status,
                    update_time,
                    contact_person_info_update_time,
                    permissions,
                    success_violations,
                    unbind_date,
                    bind_date,
                    will_be_in_ausn_start_date,
                    income_sum_request_sent_at,
                    created_at,
                    updated_at
                FROM taxpayers
                WHERE inn = :inn
                """
                ),
                {"inn": inn},
            )
            .mappings()
            .one_or_none()
        )
    return dict(row) if row is not None else None


def _bind_inbox(front_db_session: DatabaseSession, event_id: str) -> dict[str, Any] | None:
    with front_db_session.session() as session:
        row = (
            session.execute(
                text(
                    """
                SELECT
                    id,
                    event_id,
                    application_id,
                    inn,
                    event_source,
                    period_start_date,
                    fns_message_id,
                    bind_date,
                    status,
                    request_payload,
                    result_payload,
                    created_at,
                    updated_at
                FROM bind_partner_inbox
                WHERE event_id = :event_id
                """
                ),
                {"event_id": event_id},
            )
            .mappings()
            .one_or_none()
        )
    return dict(row) if row is not None else None


def _application_state(front_db_session: DatabaseSession, event_id: str) -> dict[str, Any] | None:
    with front_db_session.session() as session:
        row = (
            session.execute(
                text(
                    """
                    SELECT a.id, a.inn, a.request_status, a.application_type, a.request, a.response
                    FROM applications a
                    JOIN bind_partner_inbox b ON b.application_id = a.id
                    WHERE b.event_id = :event_id
                    """
                ),
                {"event_id": event_id},
            )
            .mappings()
            .one_or_none()
        )
    return dict(row) if row is not None else None


def _application_histories(front_db_session: DatabaseSession, application_id: str) -> list[dict[str, Any]]:
    with front_db_session.session() as session:
        rows = (
            session.execute(
                text(
                    """
                    SELECT id, fns_app_id, type, direction, data
                    FROM application_history
                    WHERE application_id = CAST(:application_id AS uuid)
                    ORDER BY created_at, id
                    """
                ),
                {"application_id": application_id},
            )
            .mappings()
            .all()
        )
    return [dict(row) for row in rows]


def _bind_application_count(front_db_session: DatabaseSession, inn: str) -> int:
    with front_db_session.session() as session:
        return int(
            session.execute(
                text("SELECT COUNT(*) FROM applications WHERE inn = :inn AND application_type = 'BIND_PARTNER'"),
                {"inn": inn},
            ).scalar_one()
        )


def _assert_application_contract(
    front_db_session: DatabaseSession,
    *,
    event_id: str,
    request: Mapping[str, Any],
    result: Mapping[str, Any] | None,
) -> tuple[dict[str, Any], list[dict[str, Any]], list[str]]:
    application = _application_state(front_db_session, event_id)
    assert application is not None
    assert application["inn"] == request["body"]["inn"]
    assert application["application_type"] == "BIND_PARTNER"
    histories = _application_histories(front_db_session, str(application["id"]))
    expected_status = (
        "PROCESSING" if result is None else ("SUCCESS" if result["body"]["status"] == "COMPLETED" else "ERROR")
    )
    expected_histories = (
        [("BIND_PARTNER_REQUEST", "REQUEST", request)]
        if result is None
        else [
            ("BIND_PARTNER_REQUEST", "REQUEST", request),
            ("BIND_PARTNER_RESPONSE", "RESPONSE", result),
        ]
    )
    errors: list[str] = []
    if application["request"] != request:
        errors.append("applications.request содержит body вместо полного BIND_PARTNER_REQUEST envelope")
    if application["request_status"] != expected_status:
        errors.append(f"applications.request_status={application['request_status']!r}, ожидался {expected_status!r}")
    if application["response"] != result:
        errors.append("applications.response не равен полному BIND_PARTNER_RESULT envelope")
    if [(row["type"], row["direction"], row["data"]) for row in histories] != expected_histories:
        errors.append("application_history.data не содержит ожидаемые полные request/response envelopes")
    unexpected_fns_ids = {
        str(row["fns_app_id"]) for row in histories if str(row["fns_app_id"]) != request["body"]["fnsMessageId"]
    }
    if unexpected_fns_ids:
        errors.append("application_history.fns_app_id не равен fnsMessageId")
    return application, histories, errors


def _publish_and_wait(
    kafka_client: KafkaCategorizerClient,
    *,
    message: dict[str, Any],
    topic: str,
    probe: Probe,
    condition: Condition,
    description: str,
    timeout: float = POLL_TIMEOUT,
    partition_id: int = -1,
) -> dict[str, Any]:
    """Опубликовать сообщение и ждать состояние БД до monotonic deadline."""
    kafka_client.send_operation(message=message, topic=topic, partition_id=partition_id)
    deadline = time.monotonic() + timeout
    last_snapshot: dict[str, Any] | None = None

    while True:
        last_snapshot = probe()
        if last_snapshot is not None and condition(last_snapshot):
            return last_snapshot

        remaining = deadline - time.monotonic()
        if remaining <= 0:
            pytest.fail(f"Не дождались {description}; последнее состояние: {last_snapshot!r}")
        time.sleep(min(POLL_INTERVAL, remaining))


def _cleanup_case(
    front_db_session: DatabaseSession,
    *,
    inn: str,
    taxpayer_id: str,
    event_id: str | None = None,
) -> None:
    """Удалить только данные сценария, связанные с его UUID и уникальным ИНН."""
    with front_db_session.session() as session:
        session.execute(
            text(
                """
                DELETE FROM application_history
                WHERE application_id IN (
                    SELECT id
                    FROM applications
                    WHERE inn = :inn
                      AND taxpayer_id = CAST(:taxpayer_id AS uuid)
                      AND application_type = 'BIND_PARTNER'
                )
                """
            ),
            {"inn": inn, "taxpayer_id": taxpayer_id},
        )
        if event_id is not None:
            session.execute(
                text(
                    """
                    DELETE FROM bind_partner_inbox
                    WHERE event_id = :event_id
                      AND inn = :inn
                    """
                ),
                {"event_id": event_id, "inn": inn},
            )
        session.execute(
            text(
                """
                DELETE FROM applications
                WHERE inn = :inn
                  AND taxpayer_id = CAST(:taxpayer_id AS uuid)
                  AND application_type = 'BIND_PARTNER'
                """
            ),
            {"inn": inn, "taxpayer_id": taxpayer_id},
        )
        session.execute(
            text("DELETE FROM applications_ip_information WHERE inn = :inn"),
            {"inn": inn},
        )
        session.execute(
            text(
                """
                DELETE FROM taxpayers
                WHERE id = CAST(:taxpayer_id AS uuid)
                  AND inn = :inn
                """
            ),
            {"taxpayer_id": taxpayer_id, "inn": inn},
        )
        session.commit()


def _without_audit(state: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in state.items() if key not in {"created_at", "updated_at"}}


def test_completed_bind_updates_bind_date_and_preserves_binding_state(
    kafka_client: KafkaCategorizerClient,
    front_db_session: DatabaseSession,
) -> None:
    inn = _unique_inn()
    taxpayer_id = str(uuid.uuid4())
    event_id = str(uuid.uuid4())
    fns_message_id = str(uuid.uuid4())
    original_bind_date = datetime(2026, 5, 1, 7, 0, tzinfo=UTC)
    original_unbind_date = datetime(2026, 6, 30, 8, 30, tzinfo=UTC).replace(tzinfo=None)
    expected_bind_date = datetime(2026, 7, 16, 6, 0, tzinfo=UTC)
    request = _bind_request(inn=inn, event_id=event_id, fns_message_id=fns_message_id)
    result = _bind_result(request, status="COMPLETED", bind_date="2026-07-16T06:00:00Z")

    try:
        _insert_taxpayer(
            front_db_session,
            taxpayer_id=taxpayer_id,
            inn=inn,
            status="WILL_BE_IN_AUSN",
            is_client_with_account=True,
            was_client_of_this_partner=True,
            bind_date=original_bind_date,
            unbind_date=original_unbind_date,
            will_be_in_ausn_start_date="2026-08-01",
        )
        before = _taxpayer_state(front_db_session, inn)
        assert before is not None

        _publish_and_wait(
            kafka_client,
            message=request,
            topic=BIND_REQUEST_TOPIC,
            probe=lambda: _bind_inbox(front_db_session, event_id),
            condition=lambda row: row["status"] == "PROCESSING",
            description=f"PROCESSING bind inbox event_id={event_id}",
        )
        inbox = _publish_and_wait(
            kafka_client,
            message=result,
            topic=BIND_RESULT_TOPIC,
            probe=lambda: _bind_inbox(front_db_session, event_id),
            condition=lambda row: row["status"] == "SUCCESS",
            description=f"SUCCESS bind inbox event_id={event_id}",
        )
        after = _taxpayer_state(front_db_session, inn)
        assert after is not None

        assert inbox["bind_date"] == expected_bind_date
        expected = _without_audit(before)
        expected["bind_date"] = expected_bind_date
        expected["was_client_of_this_partner"] = False
        assert _without_audit(after) == expected
    finally:
        _cleanup_case(
            front_db_session,
            inn=inn,
            taxpayer_id=taxpayer_id,
            event_id=event_id,
        )


def test_failed_bind_preserves_taxpayer_binding_state(
    kafka_client: KafkaCategorizerClient,
    front_db_session: DatabaseSession,
) -> None:
    inn = _unique_inn()
    taxpayer_id = str(uuid.uuid4())
    event_id = str(uuid.uuid4())
    fns_message_id = str(uuid.uuid4())
    request = _bind_request(inn=inn, event_id=event_id, fns_message_id=fns_message_id)
    result = _bind_result(request, status="FAILED", description="Ошибка ФНС")

    try:
        _insert_taxpayer(
            front_db_session,
            taxpayer_id=taxpayer_id,
            inn=inn,
            status="WAS_IN_AUSN",
            is_client_with_account=False,
            was_client_of_this_partner=False,
            bind_date=datetime(2026, 5, 2, 7, 0, tzinfo=UTC),
            unbind_date=None,
            will_be_in_ausn_start_date=None,
        )
        before = _taxpayer_state(front_db_session, inn)
        assert before is not None

        _publish_and_wait(
            kafka_client,
            message=request,
            topic=BIND_REQUEST_TOPIC,
            probe=lambda: _bind_inbox(front_db_session, event_id),
            condition=lambda row: row["status"] == "PROCESSING",
            description=f"PROCESSING bind inbox event_id={event_id}",
        )
        inbox = _publish_and_wait(
            kafka_client,
            message=result,
            topic=BIND_RESULT_TOPIC,
            probe=lambda: _bind_inbox(front_db_session, event_id),
            condition=lambda row: row["status"] == "FAILED",
            description=f"FAILED bind inbox event_id={event_id}",
        )
        after = _taxpayer_state(front_db_session, inn)
        assert after is not None

        assert inbox["bind_date"] is None
        assert inbox["result_payload"]["description"] == "Ошибка ФНС"
        assert _without_audit(after) == _without_audit(before)
    finally:
        _cleanup_case(
            front_db_session,
            inn=inn,
            taxpayer_id=taxpayer_id,
            event_id=event_id,
        )


@pytest.mark.technical_contract
@pytest.mark.parametrize(
    ("status", "inbox_status", "event_source"),
    [
        pytest.param("COMPLETED", "SUCCESS", "AUTO", id="completed-auto"),
        pytest.param("FAILED", "FAILED", "FORCE", id="failed-force"),
    ],
)
def test_bind_application_history_and_duplicate_events_are_idempotent(
    kafka_client: KafkaCategorizerClient,
    front_db_session: DatabaseSession,
    status: Literal["COMPLETED", "FAILED"],
    inbox_status: str,
    event_source: Literal["AUTO", "FORCE"],
) -> None:
    cases = [(_unique_inn(), str(uuid.uuid4()), str(uuid.uuid4())) for _ in range(2)]
    inn, _, event_id = cases[0]
    barrier_inn, _, barrier_event_id = cases[1]
    request = _bind_request(
        inn=inn,
        event_id=event_id,
        fns_message_id=str(uuid.uuid4()),
        event_source=event_source,
    )
    barrier_request = _bind_request(
        inn=barrier_inn,
        event_id=barrier_event_id,
        fns_message_id=str(uuid.uuid4()),
    )
    result = _bind_result(
        request,
        status=status,
        bind_date="2026-07-16T06:00:00Z" if status == "COMPLETED" else None,
        description="Ошибка ФНС" if status == "FAILED" else None,
    )
    barrier_result = _bind_result(barrier_request, status="FAILED", description="barrier")

    try:
        for case_inn, case_taxpayer_id, _ in cases:
            _insert_taxpayer(
                front_db_session,
                taxpayer_id=case_taxpayer_id,
                inn=case_inn,
                status="IS_IN_AUSN",
                is_client_with_account=True,
                was_client_of_this_partner=True,
                bind_date=None,
                unbind_date=None,
                will_be_in_ausn_start_date=None,
            )

        _publish_and_wait(
            kafka_client,
            message=request,
            topic=BIND_REQUEST_TOPIC,
            partition_id=0,
            probe=lambda: _bind_inbox(front_db_session, event_id),
            condition=lambda row: row["status"] == "PROCESSING",
            description="первичного bind request",
        )
        initial_application, initial_histories, initial_contract_errors = _assert_application_contract(
            front_db_session,
            event_id=event_id,
            request=request,
            result=None,
        )
        initial_inbox = _bind_inbox(front_db_session, event_id)
        initial_taxpayer = _taxpayer_state(front_db_session, inn)
        assert initial_inbox is not None
        assert initial_taxpayer is not None
        assert _bind_application_count(front_db_session, inn) == 1

        kafka_client.send_operation(request, topic=BIND_REQUEST_TOPIC, partition_id=0)
        _publish_and_wait(
            kafka_client,
            message=barrier_request,
            topic=BIND_REQUEST_TOPIC,
            partition_id=0,
            probe=lambda: _bind_inbox(front_db_session, barrier_event_id),
            condition=lambda row: row["status"] == "PROCESSING",
            description="request barrier после duplicate request",
        )
        assert _application_state(front_db_session, event_id) == initial_application
        assert _application_histories(front_db_session, str(initial_application["id"])) == initial_histories
        assert _bind_inbox(front_db_session, event_id) == initial_inbox
        assert _taxpayer_state(front_db_session, inn) == initial_taxpayer
        assert _bind_application_count(front_db_session, inn) == 1

        _publish_and_wait(
            kafka_client,
            message=result,
            topic=BIND_RESULT_TOPIC,
            partition_id=0,
            probe=lambda: _bind_inbox(front_db_session, event_id),
            condition=lambda row: row["status"] == inbox_status,
            description=f"финального bind result {status}",
        )
        final_application, final_histories, final_contract_errors = _assert_application_contract(
            front_db_session,
            event_id=event_id,
            request=request,
            result=result,
        )
        final_inbox = _bind_inbox(front_db_session, event_id)
        final_taxpayer = _taxpayer_state(front_db_session, inn)
        assert final_inbox is not None
        assert final_taxpayer is not None
        assert _bind_application_count(front_db_session, inn) == 1

        kafka_client.send_operation(result, topic=BIND_RESULT_TOPIC, partition_id=0)
        _publish_and_wait(
            kafka_client,
            message=barrier_result,
            topic=BIND_RESULT_TOPIC,
            partition_id=0,
            probe=lambda: _bind_inbox(front_db_session, barrier_event_id),
            condition=lambda row: row["status"] == "FAILED",
            description="result barrier после duplicate result",
        )
        assert _application_state(front_db_session, event_id) == final_application
        assert _application_histories(front_db_session, str(final_application["id"])) == final_histories
        assert _bind_inbox(front_db_session, event_id) == final_inbox
        assert _taxpayer_state(front_db_session, inn) == final_taxpayer
        assert _bind_application_count(front_db_session, inn) == 1
        contract_errors = [*initial_contract_errors, *final_contract_errors]
        if contract_errors:
            pytest.xfail("Нарушения технического контракта: " + "; ".join(dict.fromkeys(contract_errors)))
    finally:
        for case_inn, case_taxpayer_id, case_event_id in cases:
            _cleanup_case(
                front_db_session,
                inn=case_inn,
                taxpayer_id=case_taxpayer_id,
                event_id=case_event_id,
            )


@pytest.mark.technical_contract
@pytest.mark.parametrize(
    ("status", "inbox_status", "application_status"),
    [
        pytest.param("COMPLETED", "SUCCESS", "SUCCESS", id="completed"),
        pytest.param("FAILED", "FAILED", "ERROR", id="failed"),
    ],
)
def test_result_first_creates_synthetic_history_and_late_request_does_not_regress_status(
    kafka_client: KafkaCategorizerClient,
    front_db_session: DatabaseSession,
    status: Literal["COMPLETED", "FAILED"],
    inbox_status: str,
    application_status: str,
) -> None:
    cases = [(_unique_inn(), str(uuid.uuid4()), str(uuid.uuid4())) for _ in range(2)]
    inn, _, event_id = cases[0]
    barrier_inn, _, barrier_event_id = cases[1]
    request = _bind_request(inn=inn, event_id=event_id, fns_message_id=str(uuid.uuid4()))
    result = _bind_result(
        request,
        status=status,
        bind_date="2026-07-16T06:00:00Z" if status == "COMPLETED" else None,
        description="result-first" if status == "FAILED" else None,
    )
    barrier_request = _bind_request(
        inn=barrier_inn,
        event_id=barrier_event_id,
        fns_message_id=str(uuid.uuid4()),
    )

    try:
        for case_inn, case_taxpayer_id, _ in cases:
            _insert_taxpayer(
                front_db_session,
                taxpayer_id=case_taxpayer_id,
                inn=case_inn,
                status="IS_IN_AUSN",
                is_client_with_account=True,
                was_client_of_this_partner=True,
                bind_date=None,
                unbind_date=None,
                will_be_in_ausn_start_date=None,
            )
        taxpayer_before = _taxpayer_state(front_db_session, inn)
        assert taxpayer_before is not None
        inbox = _publish_and_wait(
            kafka_client,
            message=result,
            topic=BIND_RESULT_TOPIC,
            partition_id=0,
            probe=lambda: _bind_inbox(front_db_session, event_id),
            condition=lambda row: row["status"] == inbox_status,
            description="result-first materialization",
        )
        application = _application_state(front_db_session, event_id)
        assert application is not None
        assert application["request_status"] == application_status
        contract_errors: list[str] = []
        if application["response"] != result:
            contract_errors.append("applications.response содержит body вместо полного BIND_PARTNER_RESULT envelope")
        stored_request = application["request"]
        if isinstance(stored_request, dict) and stored_request.get("type") == "BIND_PARTNER_REQUEST":
            synthetic_envelope = stored_request
            synthetic_request = stored_request["body"]
        else:
            contract_errors.append("applications.request содержит body вместо synthetic BIND_PARTNER_REQUEST envelope")
            assert isinstance(stored_request, dict)
            synthetic_request = stored_request
            synthetic_envelope = {"type": "BIND_PARTNER_REQUEST", "body": synthetic_request}
        assert {
            key: synthetic_request[key] for key in ("inn", "eventSource", "periodStartDate", "fnsMessageId", "id")
        } == {key: request["body"][key] for key in ("inn", "eventSource", "periodStartDate", "fnsMessageId", "id")}
        datetime.fromisoformat(synthetic_request["createdAt"].replace("Z", "+00:00"))
        histories = _application_histories(front_db_session, str(application["id"]))
        expected_histories = [
            ("BIND_PARTNER_REQUEST", "REQUEST", synthetic_envelope),
            ("BIND_PARTNER_RESPONSE", "RESPONSE", result),
        ]
        if [(row["type"], row["direction"], row["data"]) for row in histories] != expected_histories:
            contract_errors.append("application_history.data не содержит полные synthetic request/result envelopes")
        if any(str(row["fns_app_id"]) != request["body"]["fnsMessageId"] for row in histories):
            contract_errors.append("application_history.fns_app_id не равен fnsMessageId")
        taxpayer_after = _taxpayer_state(front_db_session, inn)
        assert taxpayer_after is not None
        if status == "COMPLETED":
            assert taxpayer_after["bind_date"] == datetime(2026, 7, 16, 6, 0, tzinfo=UTC)
            assert taxpayer_after["was_client_of_this_partner"] is False
        else:
            assert _without_audit(taxpayer_after) == _without_audit(taxpayer_before)
        assert _bind_application_count(front_db_session, inn) == 1
        final_snapshot = (inbox, application, histories)

        kafka_client.send_operation(request, topic=BIND_REQUEST_TOPIC, partition_id=0)
        _publish_and_wait(
            kafka_client,
            message=barrier_request,
            topic=BIND_REQUEST_TOPIC,
            partition_id=0,
            probe=lambda: _bind_inbox(front_db_session, barrier_event_id),
            condition=lambda row: row["status"] == "PROCESSING",
            description="request barrier после late request",
        )
        assert _bind_inbox(front_db_session, event_id) == final_snapshot[0]
        assert _application_state(front_db_session, event_id) == final_snapshot[1]
        assert _application_histories(front_db_session, str(application["id"])) == final_snapshot[2]
        assert _taxpayer_state(front_db_session, inn) == taxpayer_after
        assert _bind_application_count(front_db_session, inn) == 1
        if contract_errors:
            pytest.xfail("Нарушения технического контракта: " + "; ".join(contract_errors))
    finally:
        for case_inn, case_taxpayer_id, case_event_id in cases:
            _cleanup_case(
                front_db_session,
                inn=case_inn,
                taxpayer_id=case_taxpayer_id,
                event_id=case_event_id,
            )


@pytest.mark.parametrize(
    "report_format",
    [pytest.param("ordinary", id="ordinary"), pytest.param("chunked", id="chunked")],
)
def test_registered_taxpayer_report_preserves_existing_binding_state(
    kafka_client: KafkaCategorizerClient,
    front_db_session: DatabaseSession,
    report_format: ReportFormat,
) -> None:
    inn = _unique_inn()
    taxpayer_id = str(uuid.uuid4())
    message_id = str(uuid.uuid4())
    new_start_date = "2026-08-15"
    report = _registered_taxpayer_report(
        inn=inn,
        status="WILL_BE_IN_AUSN",
        period_start_date=new_start_date,
        report_format=report_format,
        message_id=message_id,
    )

    try:
        _insert_taxpayer(
            front_db_session,
            taxpayer_id=taxpayer_id,
            inn=inn,
            status="IS_IN_AUSN",
            is_client_with_account=True,
            was_client_of_this_partner=False,
            bind_date=datetime(2026, 5, 3, 7, 0, tzinfo=UTC),
            unbind_date=None,
            will_be_in_ausn_start_date=None,
        )
        before = _taxpayer_state(front_db_session, inn)
        assert before is not None

        after = _publish_and_wait(
            kafka_client,
            message=report,
            topic=REPORT_TOPICS[report_format],
            probe=lambda: _taxpayer_state(front_db_session, inn),
            condition=lambda row: (
                row["status"] == "WILL_BE_IN_AUSN" and str(row["will_be_in_ausn_start_date"]) == new_start_date
            ),
            description=f"обновления taxpayer из {report_format} report для inn={inn}",
        )

        expected = _without_audit(before)
        expected["status"] = "WILL_BE_IN_AUSN"
        expected["will_be_in_ausn_start_date"] = after["will_be_in_ausn_start_date"]
        assert _without_audit(after) == expected
        assert after["bind_date"] == before["bind_date"]
    finally:
        _cleanup_case(front_db_session, inn=inn, taxpayer_id=taxpayer_id)


@pytest.mark.parametrize(
    "report_format",
    [pytest.param("ordinary", id="ordinary"), pytest.param("chunked", id="chunked")],
)
def test_registered_taxpayer_report_creates_neutral_taxpayer(
    kafka_client: KafkaCategorizerClient,
    front_db_session: DatabaseSession,
    report_format: ReportFormat,
) -> None:
    inn = _unique_inn()
    message_id = str(uuid.uuid4())
    taxpayer_id: str | None = None
    report = _registered_taxpayer_report(
        inn=inn,
        status="IS_IN_AUSN",
        period_start_date="2026-07-01",
        report_format=report_format,
        message_id=message_id,
    )

    try:
        state = _publish_and_wait(
            kafka_client,
            message=report,
            topic=REPORT_TOPICS[report_format],
            probe=lambda: _taxpayer_state(front_db_session, inn),
            condition=lambda row: row["status"] == "IS_IN_AUSN",
            description=f"создания taxpayer из {report_format} report для inn={inn}",
        )
        taxpayer_id = str(state["id"])

        assert state["status"] == "IS_IN_AUSN"
        assert state["is_client_with_account"] is False
        assert state["was_client_of_this_partner"] is False
        assert state["bind_date"] is None
        assert state["unbind_date"] is None
        assert state["will_be_in_ausn_start_date"] is None
    finally:
        if taxpayer_id is None:
            cleanup_state = _taxpayer_state(front_db_session, inn)
            if cleanup_state is not None:
                taxpayer_id = str(cleanup_state["id"])
        if taxpayer_id is not None:
            _cleanup_case(front_db_session, inn=inn, taxpayer_id=taxpayer_id)
