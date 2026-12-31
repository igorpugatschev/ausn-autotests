"""
Регрессионные проверки external auto-unbind guard для bind_partner_process.

Контракт:
- Jira PKAUSN-1766.
- Confluence page 195788891: "Гонка автопривязки и отвязки через external".
- GitLab MR ausn-core !569.

Правило тестовых данных: тесты создают и удаляют только собственные ИНН с
префиксом TEST_INN_PREFIX. Ожидаемое поведение берется из контракта, а не из
текущей реализации.
"""

from __future__ import annotations

import json
import random
import time
import uuid
from dataclasses import dataclass
from datetime import UTC
from datetime import date
from datetime import datetime
from datetime import timedelta
from typing import Any

import allure
import pytest
from sqlalchemy import text

from src.clients.database import DatabaseSession


TEST_INN_PREFIX = "99001766"
POLL_INTERVAL_SECONDS = 5
POLL_TIMEOUT_SECONDS = 330


@dataclass(frozen=True)
class GuardCase:
    name: str
    bind_status: str | None
    period: str = "current"
    updated_delta: timedelta = timedelta(minutes=-1)
    source: str = "AUTO"


NEGATIVE_GUARD_CASES = (
    GuardCase(name="no_bind_process", bind_status=None),
    GuardCase(name="failed_current_period", bind_status="FAILED"),
    GuardCase(name="processing_current_period", bind_status="PROCESSING"),
    GuardCase(name="success_previous_period", bind_status="SUCCESS", period="previous"),
    GuardCase(name="success_after_event", bind_status="SUCCESS", updated_delta=timedelta(minutes=1)),
)


def _execute(
    core_db_session: DatabaseSession,
    query: str,
    params: dict[str, Any] | None = None,
) -> None:
    """Выполнить SQL-модификацию и зафиксировать транзакцию."""
    with core_db_session.session() as session:
        session.execute(text(query), params or {})
        session.commit()


def _fetch_one(
    core_db_session: DatabaseSession,
    query: str,
    params: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Вернуть одну строку как dict."""
    with core_db_session.session() as session:
        row = session.execute(text(query), params or {}).mappings().first()
    return dict(row) if row else None


def _fetch_all(
    core_db_session: DatabaseSession,
    query: str,
    params: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Вернуть все строки как список dict."""
    with core_db_session.session() as session:
        rows = session.execute(text(query), params or {}).mappings().all()
    return [dict(row) for row in rows]


def _new_test_inn() -> str:
    """Сгенерировать 12-значный ИНН, принадлежащий только PKAUSN-1766 тестам."""
    return f"{TEST_INN_PREFIX}{random.randint(1000, 9999)}"


def _periods_json(
    current_period_start: date,
    previous_period_start: date | None = None,
) -> str:
    periods: list[dict[str, str | None]] = []
    if previous_period_start:
        periods.append(
            {
                "actualStartDate": previous_period_start.isoformat(),
                "actualEndDate": (current_period_start - timedelta(days=1)).isoformat(),
            }
        )
    periods.append(
        {
            "actualStartDate": current_period_start.isoformat(),
            "actualEndDate": None,
        }
    )
    return json.dumps(periods, ensure_ascii=False)


def _unbind_auto_event_payload(inn: str, reason_code: str) -> str:
    payload = {
        "messageId": str(uuid.uuid4()),
        "requestType": "PostUnbindPartnerRequest",
        "params": {"inn": inn},
        "error": {
            "code": reason_code,
            "message": reason_code,
            "args": [{"key": "inn", "value": inn}],
        },
    }
    return json.dumps(payload, ensure_ascii=False)


def _cleanup_test_data(core_db_session: DatabaseSession) -> None:
    """Удалить только строки, созданные этими тестами."""
    params = {"inn_prefix": f"{TEST_INN_PREFIX}%"}
    _execute(
        core_db_session,
        """
        DELETE FROM auto_unbind_processes WHERE inn LIKE :inn_prefix;
        DELETE FROM unbind_auto_events WHERE inn LIKE :inn_prefix;
        DELETE FROM bind_partner_process WHERE inn LIKE :inn_prefix;
        DELETE FROM unbind_partner_process WHERE inn LIKE :inn_prefix;
        DELETE FROM taxpayers_on_dbo WHERE inn LIKE :inn_prefix;
        DELETE FROM taxpayer_registry WHERE inn LIKE :inn_prefix;
        DELETE FROM profiles WHERE inn LIKE :inn_prefix;
        """,
        params,
    )


@pytest.fixture(autouse=True)
def cleanup_pkausn_1766_test_data(core_db_session: DatabaseSession):
    """Изолировать синтетические данные PKAUSN-1766 между запусками."""
    _cleanup_test_data(core_db_session)
    yield
    _cleanup_test_data(core_db_session)


def _insert_bound_client_dataset(
    core_db_session: DatabaseSession,
    *,
    inn: str,
    current_period_start: date,
    previous_period_start: date | None = None,
) -> None:
    periods = _periods_json(current_period_start, previous_period_start)
    _execute(
        core_db_session,
        """
        INSERT INTO profiles(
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
            'BIND',
            0,
            NOW(),
            NOW(),
            NOW()
        );

        INSERT INTO taxpayer_registry(
            inn,
            raw_periods,
            periods,
            status,
            created_date,
            updated_date
        )
        VALUES (
            :inn,
            :raw_periods,
            CAST(:periods AS jsonb),
            'SENT',
            NOW(),
            NOW()
        );

        INSERT INTO taxpayers_on_dbo(inn, created_date, updated_date)
        VALUES (:inn, NOW(), NOW());
        """,
        {
            "inn": inn,
            "raw_periods": current_period_start.isoformat(),
            "periods": periods,
        },
    )


def _insert_bind_partner_process(
    core_db_session: DatabaseSession,
    *,
    inn: str,
    source: str,
    status: str,
    period_start_date: date,
    updated_at: datetime,
) -> None:
    request_id = f"pkausn-1766-{uuid.uuid4()}"
    error_message = "PKAUSN-1766 synthetic bind failure" if status == "FAILED" else None
    _execute(
        core_db_session,
        """
        INSERT INTO bind_partner_process(
            inn,
            source,
            status,
            request_id,
            period_start_date,
            error_message,
            created_at,
            updated_at
        )
        VALUES (
            :inn,
            :source,
            :status,
            :request_id,
            :period_start_date,
            :error_message,
            :created_at,
            :updated_at
        );
        """,
        {
            "inn": inn,
            "source": source,
            "status": status,
            "request_id": request_id,
            "period_start_date": period_start_date,
            "error_message": error_message,
            "created_at": updated_at - timedelta(seconds=30),
            "updated_at": updated_at,
        },
    )


def _insert_external_taxpayer_not_bound_event(
    core_db_session: DatabaseSession,
    *,
    inn: str,
    received_at: datetime,
) -> str:
    event_id = str(uuid.uuid4())
    _execute(
        core_db_session,
        """
        INSERT INTO unbind_auto_events(
            id,
            inn,
            reason_code,
            event_source,
            status,
            data,
            received_at,
            created_at,
            updated_at
        )
        VALUES (
            :id,
            :inn,
            'TAXPAYER_NOT_BOUND',
            'EXTERNAL_REQUEST',
            'NEW',
            CAST(:data AS jsonb),
            :received_at,
            NOW(),
            NOW()
        );
        """,
        {
            "id": event_id,
            "inn": inn,
            "data": _unbind_auto_event_payload(inn, "TAXPAYER_NOT_BOUND"),
            "received_at": received_at,
        },
    )
    return event_id


def _get_event(core_db_session: DatabaseSession, event_id: str) -> dict[str, Any] | None:
    return _fetch_one(
        core_db_session,
        """
        SELECT id, inn, reason_code, event_source, status, received_at, updated_at
        FROM unbind_auto_events
        WHERE id = :event_id
        """,
        {"event_id": event_id},
    )


def _get_profile(core_db_session: DatabaseSession, inn: str) -> dict[str, Any] | None:
    return _fetch_one(
        core_db_session,
        """
        SELECT inn, registration_status, bind_partner_status, updated_date
        FROM profiles
        WHERE inn = :inn
        """,
        {"inn": inn},
    )


def _get_processes_for_event(
    core_db_session: DatabaseSession,
    event_id: str,
) -> list[dict[str, Any]]:
    return _fetch_all(
        core_db_session,
        """
        SELECT id, source_type, source_event_id, inn, reason_code, status, created_at, updated_at
        FROM auto_unbind_processes
        WHERE source_type = 'EXTERNAL_REQUEST'
          AND source_event_id = :event_id
        ORDER BY created_at DESC
        """,
        {"event_id": event_id},
    )


def _wait_for_events_finished(
    core_db_session: DatabaseSession,
    event_ids: list[str],
) -> dict[str, dict[str, Any]]:
    deadline = time.time() + POLL_TIMEOUT_SECONDS
    last_events: dict[str, dict[str, Any] | None] = {}
    while time.time() < deadline:
        last_events = {event_id: _get_event(core_db_session, event_id) for event_id in event_ids}
        if all(event and event["status"] != "NEW" for event in last_events.values()):
            return {event_id: event for event_id, event in last_events.items() if event}
        time.sleep(POLL_INTERVAL_SECONDS)

    pytest.fail(
        f"AutoUnbindJob не обработал external events за {POLL_TIMEOUT_SECONDS}s; последнее состояние: {last_events}"
    )


def _wait_for_external_auto_unbind_started(
    core_db_session: DatabaseSession,
    *,
    event_id: str,
    inn: str,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    deadline = time.time() + POLL_TIMEOUT_SECONDS
    last_state: dict[str, Any] = {}
    while time.time() < deadline:
        event = _get_event(core_db_session, event_id)
        profile = _get_profile(core_db_session, inn)
        processes = _get_processes_for_event(core_db_session, event_id)
        last_state = {"event": event, "profile": profile, "processes": processes}
        if (
            event
            and profile
            and processes
            and event["status"] in {"PROCESSING", "SUCCESS"}
            and profile["registration_status"] == "IS_NOT_AUSN_CLIENT"
            and profile["bind_partner_status"] == "NOT_BIND"
        ):
            return event, processes[0], profile
        time.sleep(POLL_INTERVAL_SECONDS)

    pytest.fail(f"External auto-unbind не стартовал за {POLL_TIMEOUT_SECONDS}s; последнее состояние: {last_state}")


def _prepare_negative_guard_case(
    core_db_session: DatabaseSession,
    *,
    case: GuardCase,
    current_period_start: date,
    previous_period_start: date,
    received_at: datetime,
) -> tuple[str, str]:
    inn = _new_test_inn()
    _insert_bound_client_dataset(
        core_db_session,
        inn=inn,
        current_period_start=current_period_start,
        previous_period_start=previous_period_start,
    )
    if case.bind_status:
        period_start_date = previous_period_start if case.period == "previous" else current_period_start
        _insert_bind_partner_process(
            core_db_session,
            inn=inn,
            source=case.source,
            status=case.bind_status,
            period_start_date=period_start_date,
            updated_at=received_at + case.updated_delta,
        )
    event_id = _insert_external_taxpayer_not_bound_event(
        core_db_session,
        inn=inn,
        received_at=received_at,
    )
    return inn, event_id


@allure.feature("UC-24 Auto Unbind")
@allure.story("External TAXPAYER_NOT_BOUND considers successful current-period bind")
@pytest.mark.integration
@pytest.mark.slow
@pytest.mark.auto_unbind
@pytest.mark.auto_unbind_external
@pytest.mark.auto_unbind_negative
@pytest.mark.pkausn_1766
def test_external_taxpayer_not_bound_skips_auto_unbind_without_success_before_event(
    core_db_session: DatabaseSession,
):
    """
    QL-001, QL-002, QL-003, QL-005, QL-008.

    Если в текущем открытом периоде нет SUCCESS bind_partner_process,
    актуального на момент received_at external-события, auto-unbind не
    запускается, профиль не переводится в IS_NOT_AUSN_CLIENT, событие
    закрывается SUCCESS.
    """
    current_period_start = date.today() - timedelta(days=1)
    previous_period_start = current_period_start - timedelta(days=365)
    received_at = datetime.now(UTC) - timedelta(minutes=10)

    event_to_case: dict[str, tuple[str, GuardCase]] = {}
    for case in NEGATIVE_GUARD_CASES:
        inn, event_id = _prepare_negative_guard_case(
            core_db_session,
            case=case,
            current_period_start=current_period_start,
            previous_period_start=previous_period_start,
            received_at=received_at,
        )
        event_to_case[event_id] = (inn, case)

    events = _wait_for_events_finished(core_db_session, list(event_to_case))

    for event_id, (inn, case) in event_to_case.items():
        with allure.step(f"Проверить skipped external auto-unbind для {case.name}"):
            event = events[event_id]
            processes = _get_processes_for_event(core_db_session, event_id)
            profile = _get_profile(core_db_session, inn)

            assert event["status"] == "SUCCESS", f"{case.name}: skipped event должен закрываться SUCCESS, event={event}"
            assert processes == [], f"{case.name}: auto_unbind_processes не должен создаваться, processes={processes}"
            assert profile is not None, f"{case.name}: профиль должен существовать"
            assert profile["registration_status"] == "AUSN_CLIENT", (
                f"{case.name}: профиль не должен уходить в IS_NOT_AUSN_CLIENT, profile={profile}"
            )
            assert profile["bind_partner_status"] == "BIND", (
                f"{case.name}: bind_partner_status не должен меняться, profile={profile}"
            )


@allure.feature("UC-24 Auto Unbind")
@allure.story("Successful FORCE bind permits external TAXPAYER_NOT_BOUND")
@pytest.mark.integration
@pytest.mark.slow
@pytest.mark.auto_unbind
@pytest.mark.auto_unbind_external
@pytest.mark.pkausn_1766
def test_external_taxpayer_not_bound_starts_auto_unbind_after_force_success(
    core_db_session: DatabaseSession,
):
    """
    QL-004, QL-007.

    SUCCESS bind_partner_process с source=FORCE в текущем периоде и
    updated_at <= unbind_auto_events.received_at подтверждает, что первичная
    привязка уже была. External TAXPAYER_NOT_BOUND после этого должен запустить
    auto-unbind по стандартному external flow.
    """
    inn = _new_test_inn()
    current_period_start = date.today() - timedelta(days=1)
    received_at = datetime.now(UTC) - timedelta(minutes=10)
    _insert_bound_client_dataset(
        core_db_session,
        inn=inn,
        current_period_start=current_period_start,
    )
    _insert_bind_partner_process(
        core_db_session,
        inn=inn,
        source="FORCE",
        status="SUCCESS",
        period_start_date=current_period_start,
        updated_at=received_at - timedelta(minutes=1),
    )
    event_id = _insert_external_taxpayer_not_bound_event(
        core_db_session,
        inn=inn,
        received_at=received_at,
    )

    event, process, profile = _wait_for_external_auto_unbind_started(
        core_db_session,
        event_id=event_id,
        inn=inn,
    )

    assert event["status"] in {"PROCESSING", "SUCCESS"}, event
    assert process["source_type"] == "EXTERNAL_REQUEST", process
    assert str(process["source_event_id"]) == event_id, process
    assert process["inn"] == inn, process
    assert process["reason_code"] == "TAXPAYER_NOT_BOUND", process
    assert process["status"] in {"NEW", "PROCESSING", "FAILED", "SUCCESS"}, process
    assert profile["registration_status"] == "IS_NOT_AUSN_CLIENT", profile
    assert profile["bind_partner_status"] == "NOT_BIND", profile
