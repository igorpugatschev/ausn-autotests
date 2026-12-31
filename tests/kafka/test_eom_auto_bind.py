from __future__ import annotations

import json
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC
from datetime import date
from datetime import datetime
from datetime import timedelta
from typing import Any
from typing import cast

import pytest
from sqlalchemy import text
from sqlalchemy.engine import CursorResult

from src.clients.database import DatabaseSession
from src.clients.kafka import KafkaCategorizerClient


pytestmark = [pytest.mark.kafka, pytest.mark.integration, pytest.mark.slow, pytest.mark.bind_partner]
POLL_TIMEOUT = 360.0
POLL_INTERVAL = 1.0
TEST_INN_PREFIX = "79"
BIND_PARTNER_REQUEST_TOPIC = "ausn.bind-partner-in"
BIND_PARTNER_RESULT_TOPIC = "ausn.bind-partner-out"
STALE_RESULT_OBSERVATION_WINDOW = 20.0


@dataclass(frozen=True)
class _ScenarioIds:
    inn: str
    event_id: str
    confirmation_token: str
    front_taxpayer_id: str

    @classmethod
    def create(cls) -> _ScenarioIds:
        inn_body = f"{TEST_INN_PREFIX}{uuid.uuid4().int % 10**8:08d}"
        digits = [int(digit) for digit in inn_body]
        first_checksum = (
            sum(weight * digit for weight, digit in zip((7, 2, 4, 10, 3, 5, 9, 4, 6, 8), digits, strict=True)) % 11 % 10
        )
        second_checksum = (
            sum(
                weight * digit
                for weight, digit in zip(
                    (3, 7, 2, 4, 10, 3, 5, 9, 4, 6, 8),
                    [*digits, first_checksum],
                    strict=True,
                )
            )
            % 11
            % 10
        )
        return cls(
            inn=f"{inn_body}{first_checksum}{second_checksum}",
            event_id=f"qa-eom-bind-{uuid.uuid4()}",
            confirmation_token=f"qa-eom-token-{uuid.uuid4()}",
            front_taxpayer_id=str(uuid.uuid4()),
        )


def _execute(db: DatabaseSession, sql: str, params: dict[str, Any]) -> None:
    with db.session() as session:
        session.execute(text(sql), params)
        session.commit()


def _fetch_one(db: DatabaseSession, sql: str, params: dict[str, Any]) -> dict[str, Any] | None:
    with db.session() as session:
        row = session.execute(text(sql), params).mappings().one_or_none()
    return dict(row) if row is not None else None


def _scenario_inn_is_available(
    core_db: DatabaseSession,
    front_db: DatabaseSession,
    *,
    inn: str,
) -> bool:
    core_usage = _fetch_one(
        core_db,
        """
        SELECT
            (SELECT COUNT(*) FROM profiles WHERE inn = :inn)
            + (SELECT COUNT(*) FROM taxpayer_registry WHERE inn = :inn)
            + (SELECT COUNT(*) FROM taxpayers_on_dbo WHERE inn = :inn)
            + (SELECT COUNT(*) FROM eom_events WHERE inn = :inn)
            + (SELECT COUNT(*) FROM bind_partner_process WHERE inn = :inn)
            AS match_count
        """,
        {"inn": inn},
    )
    front_usage = _fetch_one(
        front_db,
        """
        SELECT
            (SELECT COUNT(*) FROM taxpayers WHERE inn = :inn)
            + (SELECT COUNT(*) FROM applications WHERE inn = :inn)
            + (SELECT COUNT(*) FROM bind_partner_inbox WHERE inn = :inn)
            AS match_count
        """,
        {"inn": inn},
    )
    assert core_usage is not None
    assert front_usage is not None
    return int(core_usage["match_count"]) == 0 and int(front_usage["match_count"]) == 0


def _allocate_scenario_ids(
    core_db: DatabaseSession,
    front_db: DatabaseSession,
    *,
    confirmation_token: str | None = None,
    excluded_inns: frozenset[str] = frozenset(),
) -> _ScenarioIds:
    for _ in range(100):
        candidate = _ScenarioIds.create()
        if candidate.inn in excluded_inns:
            continue
        if not _scenario_inn_is_available(core_db, front_db, inn=candidate.inn):
            continue
        if confirmation_token is None:
            return candidate
        return _ScenarioIds(
            inn=candidate.inn,
            event_id=candidate.event_id,
            confirmation_token=confirmation_token,
            front_taxpayer_id=candidate.front_taxpayer_id,
        )
    pytest.fail("Не удалось выделить свободный synthetic INN за 100 попыток")


def _taxpayer_on_dbo(db: DatabaseSession, *, inn: str) -> dict[str, Any] | None:
    return _fetch_one(
        db,
        """
        SELECT inn, created_date, updated_date
        FROM taxpayers_on_dbo
        WHERE inn = :inn
        """,
        {"inn": inn},
    )


def _wait_until(
    probe: Callable[[], dict[str, Any] | None],
    condition: Callable[[dict[str, Any]], bool],
    *,
    description: str,
    timeout: float = POLL_TIMEOUT,
) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    last_snapshot: dict[str, Any] | None = None
    while time.monotonic() < deadline:
        last_snapshot = probe()
        if last_snapshot is not None and condition(last_snapshot):
            return last_snapshot
        time.sleep(POLL_INTERVAL)
    pytest.fail(f"Не дождались {description}; последнее состояние: {last_snapshot!r}")


def _insert_core_taxpayer_without_dbo(db: DatabaseSession, *, inn: str) -> None:
    current_period_start = date.today()
    _execute(
        db,
        """
        INSERT INTO profiles (
            inn,
            permission,
            registration_status,
            bind_partner_status,
            bind_partner_attempts,
            bind_partner_date,
            created_date,
            updated_date
        )
        VALUES (
            :inn,
            'TAXES',
            'AUSN_CLIENT',
            'NOT_BIND',
            0,
            NOW(),
            NOW(),
            NOW()
        );

        INSERT INTO taxpayer_registry (
            inn,
            raw_periods,
            periods,
            status,
            created_date,
            updated_date
        )
        VALUES (
            :inn,
            :period_start,
            jsonb_build_array(
                jsonb_build_object(
                    'actualStartDate', :period_start,
                    'actualEndDate', NULL
                )
            ),
            'SENT',
            NOW(),
            NOW()
        );
        """,
        {"inn": inn, "period_start": current_period_start.isoformat()},
    )


def _insert_taxpayer_on_dbo(db: DatabaseSession, *, inn: str) -> None:
    _execute(
        db,
        """
        INSERT INTO taxpayers_on_dbo (inn, created_date, updated_date)
        VALUES (:inn, NOW(), NOW());
        """,
        {"inn": inn},
    )


def _insert_ready_core_taxpayer(db: DatabaseSession, *, inn: str) -> None:
    _insert_core_taxpayer_without_dbo(db, inn=inn)
    _insert_taxpayer_on_dbo(db, inn=inn)


def _insert_front_taxpayer(db: DatabaseSession, *, inn: str, front_taxpayer_id: str) -> None:
    _execute(
        db,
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
            contact_person_info_update_status,
            created_at,
            updated_at
        )
        VALUES (
            CAST(:front_taxpayer_id AS uuid),
            :inn,
            'QA',
            'EOM',
            'WILL_BE_IN_AUSN',
            true,
            true,
            NULL,
            'CONFIRMED',
            NOW(),
            NOW()
        );
        """,
        {"inn": inn, "front_taxpayer_id": front_taxpayer_id},
    )


def _insert_event_bound(
    db: DatabaseSession,
    *,
    inn: str,
    event_id: str,
    confirmation_token: str,
    event_created_at: datetime | None = None,
    status: str = "NEW",
    archived: bool = False,
) -> None:
    created_at = event_created_at or datetime.now(UTC)
    _execute(
        db,
        """
        INSERT INTO eom_events (
            id,
            confirmation_token,
            event_type,
            inn,
            event_created_at,
            status,
            data,
            received_at,
            protocol_version,
            archived,
            created_at,
            updated_at
        )
        VALUES (
            :event_id,
            :confirmation_token,
            'EventBound',
            :inn,
            :event_created_at,
            :status,
            CAST(:data AS jsonb),
            :event_created_at,
            '1.3.1',
            :archived,
            NOW(),
            NOW()
        );
        """,
        {
            "inn": inn,
            "event_id": event_id,
            "confirmation_token": confirmation_token,
            "event_created_at": created_at,
            "status": status,
            "archived": archived,
            "data": '{"eventBound": {"reason": "REGISTRATION"}}',
        },
    )


def _insert_failed_process_past_retry_deadline(
    db: DatabaseSession,
    *,
    inn: str,
    event_id: str,
) -> None:
    now = datetime.now(UTC)
    _execute(
        db,
        """
        INSERT INTO bind_partner_process (
            inn,
            source,
            status,
            event_id,
            eom_event_id,
            reason_code,
            bind_date,
            finished_at,
            period_start_date,
            retry_attempts,
            next_retry_at,
            retry_deadline_at,
            last_failure_reason,
            error_message,
            created_at,
            updated_at
        )
        VALUES (
            :inn,
            'EOM',
            'FAILED',
            CAST(:process_event_id AS uuid),
            :event_id,
            'REGISTRATION',
            NULL,
            :now,
            :period_start_date,
            4,
            :next_retry_at,
            :retry_deadline_at,
            'QA EOM retry failed',
            'QA EOM retry failed',
            :now,
            :now
        );
        """,
        {
            "inn": inn,
            "event_id": event_id,
            "process_event_id": str(uuid.uuid4()),
            "now": now,
            "period_start_date": date.today(),
            "next_retry_at": now - timedelta(seconds=2),
            "retry_deadline_at": now - timedelta(seconds=1),
        },
    )


def _insert_processing_process(
    db: DatabaseSession,
    *,
    inn: str,
    event_id: str,
    created_at: datetime,
) -> None:
    _execute(
        db,
        """
        INSERT INTO bind_partner_process (
            inn,
            source,
            status,
            event_id,
            eom_event_id,
            reason_code,
            bind_date,
            finished_at,
            period_start_date,
            retry_attempts,
            retry_deadline_at,
            event_sent_at,
            created_at,
            updated_at
        )
        VALUES (
            :inn,
            'EOM',
            'PROCESSING',
            CAST(:process_event_id AS uuid),
            :event_id,
            'REGISTRATION',
            :created_at,
            NULL,
            :period_start_date,
            0,
            :retry_deadline_at,
            NOW(),
            :created_at,
            :created_at
        );
        """,
        {
            "inn": inn,
            "event_id": event_id,
            "process_event_id": str(uuid.uuid4()),
            "created_at": created_at,
            "period_start_date": date.today(),
            "retry_deadline_at": created_at + timedelta(days=14),
        },
    )


def _mark_owned_event_canceled_after_newer_capture(
    db: DatabaseSession,
    *,
    inn: str,
    old_event_id: str,
    new_event_id: str,
) -> None:
    with db.session() as session:
        result = session.execute(
            text(
                """
                UPDATE eom_events AS old_event
                SET status = 'CANCELED',
                    archived = true,
                    updated_at = NOW()
                FROM eom_events AS new_event
                WHERE old_event.id = :old_event_id
                  AND old_event.inn = :inn
                  AND old_event.event_type = 'EventBound'
                  AND old_event.status = 'PROCESSING'
                  AND new_event.id = :new_event_id
                  AND new_event.inn = old_event.inn
                  AND new_event.event_type = old_event.event_type
                  AND new_event.status = 'NEW'
                  AND new_event.archived = false
                  AND new_event.event_created_at > old_event.event_created_at
                """
            ),
            {
                "inn": inn,
                "old_event_id": old_event_id,
                "new_event_id": new_event_id,
            },
        )
        cursor_result = cast(CursorResult[Any], result)
        assert cursor_result.rowcount == 1
        session.commit()


def _core_process(db: DatabaseSession, *, inn: str, event_id: str) -> dict[str, Any] | None:
    return _fetch_one(
        db,
        """
        SELECT
            id,
            inn,
            source,
            status,
            event_id,
            eom_event_id,
            reason_code,
            bind_date,
            period_start_date,
            retry_attempts,
            next_retry_at,
            retry_deadline_at,
            last_failure_reason,
            error_message,
            finished_at,
            created_at,
            updated_at
        FROM bind_partner_process
        WHERE inn = :inn
          AND eom_event_id = :event_id
        ORDER BY created_at DESC, id DESC
        LIMIT 1
        """,
        {"inn": inn, "event_id": event_id},
    )


def _core_process_count(db: DatabaseSession, *, event_id: str) -> int:
    row = _fetch_one(
        db,
        """
        SELECT COUNT(*) AS process_count
        FROM bind_partner_process
        WHERE eom_event_id = :event_id
        """,
        {"event_id": event_id},
    )
    assert row is not None
    return int(row["process_count"])


def _eom_event(db: DatabaseSession, *, inn: str, event_id: str) -> dict[str, Any] | None:
    return _fetch_one(
        db,
        """
        SELECT
            id,
            confirmation_token,
            event_type,
            inn,
            event_created_at,
            status,
            data,
            archived,
            confirmed_at,
            updated_at
        FROM eom_events
        WHERE id = :event_id
          AND inn = :inn
        """,
        {"inn": inn, "event_id": event_id},
    )


def _profile(db: DatabaseSession, *, inn: str) -> dict[str, Any] | None:
    return _fetch_one(
        db,
        """
        SELECT
            inn,
            registration_status,
            bind_partner_status,
            bind_partner_date,
            bind_partner_attempts,
            bind_partner_last_attempt_at,
            updated_date
        FROM profiles
        WHERE inn = :inn
        """,
        {"inn": inn},
    )


def _front_inbox(db: DatabaseSession, *, inn: str, event_id: str) -> dict[str, Any] | None:
    return _fetch_one(
        db,
        """
        SELECT
            id,
            event_id,
            inn,
            event_source,
            status,
            eom_token,
            eom_event_id,
            reason_code,
            bind_date,
            request_payload,
            result_description,
            result_sent_at,
            updated_at
        FROM bind_partner_inbox
        WHERE eom_event_id = :event_id
          AND inn = :inn
        """,
        {"inn": inn, "event_id": event_id},
    )


def _front_taxpayer(db: DatabaseSession, *, inn: str, front_taxpayer_id: str) -> dict[str, Any] | None:
    return _fetch_one(
        db,
        """
        SELECT
            id,
            inn,
            status,
            is_client_with_account,
            was_client_of_this_partner,
            bind_date,
            updated_at
        FROM taxpayers
        WHERE id = CAST(:front_taxpayer_id AS uuid)
          AND inn = :inn
        """,
        {"inn": inn, "front_taxpayer_id": front_taxpayer_id},
    )


def _cleanup_scenario(
    core_db: DatabaseSession,
    front_db: DatabaseSession,
    *,
    inn: str,
    event_id: str,
    front_taxpayer_id: str,
) -> None:
    _execute(
        front_db,
        """
        DELETE FROM markup_items
        WHERE operation_id IN (
            SELECT id
            FROM operations
            WHERE taxpayer_id = CAST(:front_taxpayer_id AS uuid)
        );

        DELETE FROM operations_to_reprocess
        WHERE operation_id IN (
            SELECT id
            FROM operations
            WHERE taxpayer_id = CAST(:front_taxpayer_id AS uuid)
        );

        DELETE FROM operations
        WHERE taxpayer_id = CAST(:front_taxpayer_id AS uuid);

        DELETE FROM application_history
        WHERE application_id IN (
            SELECT id
            FROM applications
            WHERE inn = :inn
              AND taxpayer_id = CAST(:front_taxpayer_id AS uuid)
        );

        DELETE FROM bind_partner_inbox
        WHERE inn = :inn
          AND (
              eom_event_id = :event_id
              OR application_id IN (
                  SELECT id
                  FROM applications
                  WHERE inn = :inn
                    AND taxpayer_id = CAST(:front_taxpayer_id AS uuid)
              )
          );

        DELETE FROM applications
        WHERE inn = :inn
          AND taxpayer_id = CAST(:front_taxpayer_id AS uuid);

        DELETE FROM taxpayers
        WHERE id = CAST(:front_taxpayer_id AS uuid)
          AND inn = :inn;
        """,
        {"inn": inn, "event_id": event_id, "front_taxpayer_id": front_taxpayer_id},
    )
    _execute(
        core_db,
        """
        DELETE FROM bind_partner_process
        WHERE inn = :inn
          AND (
              eom_event_id = :event_id
              OR (
                  source = 'AUTO'
                  AND eom_event_id IS NULL
              )
          );

        DELETE FROM eom_events
        WHERE id = :event_id
          AND inn = :inn;

        DELETE FROM taxpayers_on_dbo
        WHERE inn = :inn;

        DELETE FROM taxpayer_registry
        WHERE inn = :inn;

        DELETE FROM profiles
        WHERE inn = :inn;
        """,
        {"inn": inn, "event_id": event_id},
    )


def _wait_for_eom_request(
    kafka_client: KafkaCategorizerClient,
    *,
    scenario: _ScenarioIds,
    process: dict[str, Any],
) -> dict[str, Any]:
    process_event_id = str(process["event_id"])
    request_message = kafka_client.wait_for_topic_message(
        topic=BIND_PARTNER_REQUEST_TOPIC,
        correlation_ids=[process_event_id, scenario.event_id, scenario.inn],
        timeout=POLL_TIMEOUT,
    )
    assert request_message is not None
    request = request_message.get("value", request_message)
    if isinstance(request, str):
        request = json.loads(request)
    assert isinstance(request, dict)
    return request


def _accelerate_owned_retry(
    db: DatabaseSession,
    *,
    process_id: int,
    inn: str,
) -> None:
    with db.session() as session:
        result = session.execute(
            text(
                """
                UPDATE bind_partner_process
                SET next_retry_at = NOW() - INTERVAL '1 second',
                    updated_at = NOW()
                WHERE id = :process_id
                  AND inn = :inn
                  AND status = 'FAILED'
                """
            ),
            {"process_id": process_id, "inn": inn},
        )
        cursor_result = cast(CursorResult[Any], result)
        assert cursor_result.rowcount == 1
        session.commit()


def _assert_stale_result_ignored(
    db: DatabaseSession,
    *,
    scenario: _ScenarioIds,
    process_id: int,
    current_event_id: str,
) -> None:
    deadline = time.monotonic() + STALE_RESULT_OBSERVATION_WINDOW
    while time.monotonic() < deadline:
        process = _core_process(db, inn=scenario.inn, event_id=scenario.event_id)
        assert process is not None
        assert int(process["id"]) == process_id
        assert process["status"] != "SUCCESS"
        assert str(process["event_id"]) == current_event_id
        time.sleep(POLL_INTERVAL)


def test_event_bound_completes_eom_auto_bind(
    core_db_session: DatabaseSession,
    front_db_session: DatabaseSession,
    kafka_client: KafkaCategorizerClient,
) -> None:
    """Проверить EOM auto-bind по Confluence 195789240 и финальному merged core-контракту."""
    first = _allocate_scenario_ids(core_db_session, front_db_session)
    second = _allocate_scenario_ids(
        core_db_session,
        front_db_session,
        confirmation_token=first.confirmation_token,
        excluded_inns=frozenset({first.inn}),
    )
    scenarios = (first, second)
    assert first.inn != second.inn
    owned_scenarios: list[_ScenarioIds] = []

    try:
        for scenario in scenarios:
            _insert_core_taxpayer_without_dbo(core_db_session, inn=scenario.inn)
            owned_scenarios.append(scenario)
            _insert_front_taxpayer(
                front_db_session,
                inn=scenario.inn,
                front_taxpayer_id=scenario.front_taxpayer_id,
            )
            _insert_event_bound(
                core_db_session,
                inn=scenario.inn,
                event_id=scenario.event_id,
                confirmation_token=scenario.confirmation_token,
            )

        initial_events = {
            scenario.event_id: _eom_event(core_db_session, inn=scenario.inn, event_id=scenario.event_id)
            for scenario in scenarios
        }
        assert all(event is not None for event in initial_events.values())
        assert all(event["status"] == "NEW" for event in initial_events.values() if event is not None)
        assert all(_core_process_count(core_db_session, event_id=scenario.event_id) == 0 for scenario in scenarios)

        _insert_taxpayer_on_dbo(core_db_session, inn=first.inn)
        first_process_started = _wait_until(
            lambda: _core_process(core_db_session, inn=first.inn, event_id=first.event_id),
            lambda row: row["event_id"] is not None,
            description=f"started EOM bind process inn={first.inn}",
        )
        first_request = _wait_for_eom_request(
            kafka_client,
            scenario=first,
            process=first_process_started,
        )
        first_process = _wait_until(
            lambda: _core_process(core_db_session, inn=first.inn, event_id=first.event_id),
            lambda row: row["status"] == "SUCCESS",
            description=f"SUCCESS EOM bind process inn={first.inn}",
        )

        second_process_before_release = _core_process(
            core_db_session,
            inn=second.inn,
            event_id=second.event_id,
        )
        events_at_barrier = {
            scenario.event_id: _eom_event(core_db_session, inn=scenario.inn, event_id=scenario.event_id)
            for scenario in scenarios
        }
        first_event_at_barrier = events_at_barrier[first.event_id]
        second_event_at_barrier = events_at_barrier[second.event_id]
        assert second_process_before_release is None
        assert _core_process_count(core_db_session, event_id=first.event_id) == 1
        assert _core_process_count(core_db_session, event_id=second.event_id) == 0
        assert first_event_at_barrier is not None
        assert second_event_at_barrier is not None
        assert first_event_at_barrier["status"] == "PROCESSING"
        assert second_event_at_barrier["status"] == "NEW"
        assert all(event["status"] != "CONFIRMED" for event in events_at_barrier.values() if event is not None)

        _insert_taxpayer_on_dbo(core_db_session, inn=second.inn)
        second_process_started = _wait_until(
            lambda: _core_process(core_db_session, inn=second.inn, event_id=second.event_id),
            lambda row: row["event_id"] is not None,
            description=f"started EOM bind process inn={second.inn}",
        )
        second_request = _wait_for_eom_request(
            kafka_client,
            scenario=second,
            process=second_process_started,
        )
        second_process = _wait_until(
            lambda: _core_process(core_db_session, inn=second.inn, event_id=second.event_id),
            lambda row: row["status"] == "SUCCESS",
            description=f"SUCCESS EOM bind process inn={second.inn}",
        )

        processes = {
            first.event_id: first_process,
            second.event_id: second_process,
        }
        requests = {
            first.event_id: first_request,
            second.event_id: second_request,
        }
        for scenario in scenarios:
            process = processes[scenario.event_id]
            request = requests[scenario.event_id]
            inbox = _wait_until(
                lambda scenario=scenario: _front_inbox(
                    front_db_session,
                    inn=scenario.inn,
                    event_id=scenario.event_id,
                ),
                lambda row: row["status"] == "SUCCESS",
                description=f"SUCCESS front bind inbox inn={scenario.inn}",
            )
            profile = _wait_until(
                lambda scenario=scenario: _profile(core_db_session, inn=scenario.inn),
                lambda row: row["bind_partner_status"] == "BIND",
                description=f"BIND core profile inn={scenario.inn}",
            )
            front_taxpayer = _wait_until(
                lambda scenario=scenario: _front_taxpayer(
                    front_db_session,
                    inn=scenario.inn,
                    front_taxpayer_id=scenario.front_taxpayer_id,
                ),
                lambda row: row["was_client_of_this_partner"] is False,
                description=f"materialized front taxpayer inn={scenario.inn}",
            )
            event = _eom_event(core_db_session, inn=scenario.inn, event_id=scenario.event_id)
            assert event is not None
            stored_request = inbox["request_payload"]
            request_bind_date = request["body"]["bindDate"]
            assert isinstance(request_bind_date, str)
            parsed_request_bind_date = datetime.fromisoformat(request_bind_date.replace("Z", "+00:00"))

            assert _core_process_count(core_db_session, event_id=scenario.event_id) == 1
            assert process["source"] == "EOM"
            assert process["eom_event_id"] == scenario.event_id
            assert process["reason_code"] == "REGISTRATION"
            assert process["status"] == "SUCCESS"
            assert request["type"] == "BIND_PARTNER_EOM_REQUEST"
            assert request["body"]["eventSource"] == "EOM"
            assert request["body"]["eomToken"] == scenario.confirmation_token
            assert request["body"]["eomEventId"] == scenario.event_id
            assert request["body"]["id"] == str(process["event_id"])
            assert request["body"]["inn"] == scenario.inn
            assert request["body"]["reasonCode"] == "REGISTRATION"
            assert parsed_request_bind_date == event["event_created_at"]
            assert stored_request == request["body"]
            assert profile["bind_partner_status"] == "BIND"
            assert inbox["status"] == "SUCCESS"
            assert front_taxpayer["was_client_of_this_partner"] is False
    finally:
        for scenario in reversed(owned_scenarios):
            _cleanup_scenario(
                core_db_session,
                front_db_session,
                inn=scenario.inn,
                event_id=scenario.event_id,
                front_taxpayer_id=scenario.front_taxpayer_id,
            )


def test_failed_eom_result_is_retried_with_new_event_id(
    core_db_session: DatabaseSession,
    front_db_session: DatabaseSession,
    kafka_client: KafkaCategorizerClient,
) -> None:
    """Проверить retry EOM bind и игнорирование результата предыдущей попытки."""
    scenario = _allocate_scenario_ids(core_db_session, front_db_session)
    owns_data = False

    try:
        _insert_ready_core_taxpayer(core_db_session, inn=scenario.inn)
        owns_data = True
        _insert_event_bound(
            core_db_session,
            inn=scenario.inn,
            event_id=scenario.event_id,
            confirmation_token=scenario.confirmation_token,
        )

        first_attempt = _wait_until(
            lambda: _core_process(core_db_session, inn=scenario.inn, event_id=scenario.event_id),
            lambda row: row["status"] in {"PROCESSING", "FAILED"} and row["event_id"] is not None,
            description=f"первой EOM bind попытки inn={scenario.inn}",
        )
        process_id = int(first_attempt["id"])
        first_event_id = str(first_attempt["event_id"])
        assert first_event_id

        failed = _wait_until(
            lambda: _core_process(core_db_session, inn=scenario.inn, event_id=scenario.event_id),
            lambda row: (
                row["status"] == "FAILED"
                and int(row["retry_attempts"]) >= 1
                and bool(row["last_failure_reason"])
                and row["next_retry_at"] is not None
            ),
            description=f"FAILED EOM bind с retry metadata inn={scenario.inn}",
        )
        assert int(failed["id"]) == process_id
        assert str(failed["event_id"]) == first_event_id
        assert int(failed["retry_attempts"]) >= 1
        assert failed["last_failure_reason"]
        assert failed["next_retry_at"] is not None

        _accelerate_owned_retry(
            core_db_session,
            process_id=process_id,
            inn=scenario.inn,
        )
        retried = _wait_until(
            lambda: _core_process(core_db_session, inn=scenario.inn, event_id=scenario.event_id),
            lambda row: (
                int(row["id"]) == process_id
                and row["status"] in {"PROCESSING", "FAILED"}
                and row["event_id"] is not None
                and str(row["event_id"]) != first_event_id
            ),
            description=f"retry EOM bind с новым event_id inn={scenario.inn}",
        )
        current_event_id = str(retried["event_id"])
        assert current_event_id
        assert current_event_id != first_event_id

        send_result = kafka_client.send_operation(
            topic=BIND_PARTNER_RESULT_TOPIC,
            message={
                "type": "BIND_PARTNER_EOM_RESULT",
                "body": {
                    "id": first_event_id,
                    "inn": scenario.inn,
                    "source": "EOM",
                    "status": "COMPLETED",
                    "bindDate": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
                    "description": "QA stale result from the previous retry attempt",
                },
            },
        )
        assert send_result.get("offset") is not None

        _assert_stale_result_ignored(
            core_db_session,
            scenario=scenario,
            process_id=process_id,
            current_event_id=current_event_id,
        )
        final_process = _core_process(
            core_db_session,
            inn=scenario.inn,
            event_id=scenario.event_id,
        )
        assert final_process is not None
        assert final_process["status"] != "SUCCESS"
        assert str(final_process["event_id"]) == current_event_id
    finally:
        if owns_data:
            _cleanup_scenario(
                core_db_session,
                front_db_session,
                inn=scenario.inn,
                event_id=scenario.event_id,
                front_taxpayer_id=scenario.front_taxpayer_id,
            )


def test_eom_bind_expires_after_retry_deadline(
    core_db_session: DatabaseSession,
    front_db_session: DatabaseSession,
) -> None:
    """Проверить terminal expiry EOM bind после исчерпания retry deadline."""
    scenario = _allocate_scenario_ids(core_db_session, front_db_session)
    owns_data = False

    try:
        _insert_ready_core_taxpayer(core_db_session, inn=scenario.inn)
        owns_data = True
        _insert_event_bound(
            core_db_session,
            inn=scenario.inn,
            event_id=scenario.event_id,
            confirmation_token=scenario.confirmation_token,
            status="PROCESSING",
        )
        _insert_failed_process_past_retry_deadline(
            core_db_session,
            inn=scenario.inn,
            event_id=scenario.event_id,
        )

        initial_process = _core_process(
            core_db_session,
            inn=scenario.inn,
            event_id=scenario.event_id,
        )
        assert initial_process is not None
        assert initial_process["source"] == "EOM"
        assert initial_process["status"] == "FAILED"
        assert initial_process["reason_code"] == "REGISTRATION"
        assert int(initial_process["retry_attempts"]) == 4
        assert initial_process["next_retry_at"] < datetime.now(UTC)
        assert initial_process["retry_deadline_at"] < datetime.now(UTC)
        assert _core_process_count(core_db_session, event_id=scenario.event_id) == 1

        expired_process = _wait_until(
            lambda: _core_process(
                core_db_session,
                inn=scenario.inn,
                event_id=scenario.event_id,
            ),
            lambda row: row["status"] == "EXPIRED",
            description=f"EXPIRED EOM bind process inn={scenario.inn}",
        )
        expired_event = _wait_until(
            lambda: _eom_event(
                core_db_session,
                inn=scenario.inn,
                event_id=scenario.event_id,
            ),
            lambda row: row["status"] == "EXPIRED" and row["archived"] is True,
            description=f"EXPIRED archived EventBound inn={scenario.inn}",
        )
        profile = _profile(core_db_session, inn=scenario.inn)

        assert _core_process_count(core_db_session, event_id=scenario.event_id) == 1
        assert expired_process["source"] == "EOM"
        assert expired_process["status"] == "EXPIRED"
        assert expired_process["reason_code"] == "REGISTRATION"
        assert int(expired_process["retry_attempts"]) == 5
        assert expired_process["finished_at"] is not None
        assert expired_process["last_failure_reason"]
        assert expired_event["status"] == "EXPIRED"
        assert expired_event["archived"] is True
        assert expired_event["confirmed_at"] is None
        assert profile is not None
        assert profile["bind_partner_status"] == "NOT_BIND"
    finally:
        if owns_data:
            _cleanup_scenario(
                core_db_session,
                front_db_session,
                inn=scenario.inn,
                event_id=scenario.event_id,
                front_taxpayer_id=scenario.front_taxpayer_id,
            )


def test_newer_event_bound_cancels_obsolete_process(
    core_db_session: DatabaseSession,
    front_db_session: DatabaseSession,
) -> None:
    """Проверить отмену obsolete EOM process при обработке более нового EventBound."""
    old_scenario = _allocate_scenario_ids(core_db_session, front_db_session)
    new_scenario = _ScenarioIds(
        inn=old_scenario.inn,
        event_id=f"qa-eom-bind-{uuid.uuid4()}",
        confirmation_token=f"qa-eom-token-{uuid.uuid4()}",
        front_taxpayer_id=old_scenario.front_taxpayer_id,
    )
    old_created_at = datetime.now(UTC) - timedelta(minutes=2)
    new_created_at = old_created_at + timedelta(minutes=1)
    owns_data = False

    try:
        _insert_ready_core_taxpayer(core_db_session, inn=old_scenario.inn)
        owns_data = True
        _insert_event_bound(
            core_db_session,
            inn=old_scenario.inn,
            event_id=old_scenario.event_id,
            confirmation_token=old_scenario.confirmation_token,
            event_created_at=old_created_at,
            status="PROCESSING",
        )
        _insert_processing_process(
            core_db_session,
            inn=old_scenario.inn,
            event_id=old_scenario.event_id,
            created_at=old_created_at,
        )
        _insert_event_bound(
            core_db_session,
            inn=new_scenario.inn,
            event_id=new_scenario.event_id,
            confirmation_token=new_scenario.confirmation_token,
            event_created_at=new_created_at,
        )
        _mark_owned_event_canceled_after_newer_capture(
            core_db_session,
            inn=old_scenario.inn,
            old_event_id=old_scenario.event_id,
            new_event_id=new_scenario.event_id,
        )

        initial_old_process = _core_process(
            core_db_session,
            inn=old_scenario.inn,
            event_id=old_scenario.event_id,
        )
        initial_new_event = _eom_event(
            core_db_session,
            inn=new_scenario.inn,
            event_id=new_scenario.event_id,
        )
        assert initial_old_process is not None
        assert initial_old_process["status"] == "PROCESSING"
        assert initial_new_event is not None
        assert initial_new_event["status"] == "NEW"
        assert new_created_at > old_created_at
        assert _core_process_count(core_db_session, event_id=new_scenario.event_id) == 0
        assert _taxpayer_on_dbo(core_db_session, inn=new_scenario.inn) is not None

        new_process = _wait_until(
            lambda: _core_process(
                core_db_session,
                inn=new_scenario.inn,
                event_id=new_scenario.event_id,
            ),
            lambda row: row["source"] == "EOM",
            description=f"new EOM bind process inn={new_scenario.inn}",
        )
        old_process = _wait_until(
            lambda: _core_process(
                core_db_session,
                inn=old_scenario.inn,
                event_id=old_scenario.event_id,
            ),
            lambda row: row["status"] == "CANCELED",
            description=f"CANCELED obsolete EOM bind process inn={old_scenario.inn}",
        )
        old_event = _eom_event(
            core_db_session,
            inn=old_scenario.inn,
            event_id=old_scenario.event_id,
        )
        new_event = _eom_event(
            core_db_session,
            inn=new_scenario.inn,
            event_id=new_scenario.event_id,
        )

        assert old_event is not None
        assert new_event is not None
        assert old_event["status"] == "CANCELED"
        assert old_event["archived"] is True
        assert old_process["source"] == "EOM"
        assert old_process["status"] == "CANCELED"
        assert old_process["finished_at"] is not None
        assert old_process["last_failure_reason"] == "Linked EOM event is obsolete"
        assert new_event["status"] == "PROCESSING"
        assert new_event["archived"] is False
        assert new_process["source"] == "EOM"
        assert new_process["eom_event_id"] == new_scenario.event_id
        assert new_process["reason_code"] == "REGISTRATION"
        assert _core_process_count(core_db_session, event_id=new_scenario.event_id) == 1
        assert (
            _front_taxpayer(
                front_db_session,
                inn=new_scenario.inn,
                front_taxpayer_id=new_scenario.front_taxpayer_id,
            )
            is None
        )
    finally:
        if owns_data:
            _cleanup_scenario(
                core_db_session,
                front_db_session,
                inn=new_scenario.inn,
                event_id=new_scenario.event_id,
                front_taxpayer_id=new_scenario.front_taxpayer_id,
            )
            _cleanup_scenario(
                core_db_session,
                front_db_session,
                inn=old_scenario.inn,
                event_id=old_scenario.event_id,
                front_taxpayer_id=old_scenario.front_taxpayer_id,
            )
