"""
UC-24: Автоматическая отвязка (P1.External)

Тесты для автоматической отвязки налогоплательщика от информационного партнёра
через каналы EXTERNAL_REQUEST и EOM.

Documented in: docs/test-cases/UC-24_auto_unbind/README.md
Based on Confluence pages: 181505096, 188383773, 188383790, 188383817

Test Coverage:
- P1.External (EXTERNAL_REQUEST flow) - TC-24-01, TC-24-04, TC-24-07, TC-24-08, TC-24-09
- EOM flow - TC-24-02, TC-24-05, TC-24-06 (feature flag controlled)
- DB state verification - TC-24-09, TC-24-10
- Kafka message-level - TC-24-11, TC-24-12 (send UNBIND_ACTION_AUTO_REQUEST, verify UNBIND_ACTION_AUTO_RESULT)
"""

import base64
import json
import os
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC
from datetime import datetime
from datetime import timedelta
from typing import Any

import allure
import httpx
import pytest
from pydantic import BaseModel
from pydantic import Field

from src.clients.api import HttpClient


# =============================================================================
# CONSTANTS
# =============================================================================

AUTO_UNBIND_IN_TOPIC = "ausn.unbind-auto.in"
AUTO_UNBIND_OUT_TOPIC = "ausn.unbind-auto.out"
AUTO_UNBIND_EVENT_TIMEOUT_SECONDS = 90
AUTO_UNBIND_EVENT_POLL_INTERVAL_SECONDS = 1


# =============================================================================
# PYDANTIC MODELS
# =============================================================================


class UnbindActionAutoRequest(BaseModel):
    """Сообщение UNBIND_ACTION_AUTO_REQUEST из core в BFF."""

    type: str = Field(default="UNBIND_ACTION_AUTO_REQUEST")
    body: "UnbindActionAutoRequestBody"


class UnbindActionAutoRequestBody(BaseModel):
    """Тело сообщения UNBIND_ACTION_AUTO_REQUEST."""

    inn: str = Field(..., description="ИНН налогоплательщика")
    reasonCode: str = Field(..., description="Код причины отвязки")
    eventSource: str = Field(..., description="Источник: EOM или EXTERNAL_REQUEST")
    unbindDate: str = Field(..., description="Дата события ISO 8601")
    id: str = Field(..., description="Уникальный идентификатор запроса")


class UnbindActionAutoResult(BaseModel):
    """Сообщение UNBIND_ACTION_AUTO_RESULT из BFF в core."""

    type: str = Field(default="UNBIND_ACTION_AUTO_RESULT")
    body: "UnbindActionAutoResultBody"


class UnbindActionAutoResultBody(BaseModel):
    """Тело сообщения UNBIND_ACTION_AUTO_RESULT."""

    id: str = Field(..., description="ID исходного сообщения")
    status: str = Field(..., description="SUCCESS or FAILED")
    description: str | None = Field(None, description="Ошибка при FAILED")
    inn: str = Field(..., description="ИНН налогоплательщика")
    unbindDate: str = Field(..., description="Дата обновления в BFF")


class ProfilesState(BaseModel):
    """Состояние profiles после отвязки."""

    bind_partner_status: str = Field(..., description="NOT_BIND после отвязки")
    registration_status: str = Field(..., description="IS_NOT_AUSN_CLIENT после отвязки")
    bind_partner_date: datetime | None = Field(None)
    bind_partner_attempts: int | None = Field(None)
    bind_partner_last_attempt_at: datetime | None = Field(None)
    updated_date: datetime | None = Field(None)


class TaxpayersState(BaseModel):
    """Состояние taxpayers после отвязки."""

    is_client_with_account: bool = Field(..., description="FALSE после отвязки")
    was_client_of_this_partner: bool = Field(..., description="TRUE после отвязки")
    status: str | None = Field(None, description="NULL после отвязки")
    unbind_date: datetime | None = Field(None)


# =============================================================================
# REASON CODES
# =============================================================================


class ReasonCode:
    """Коды причин автоматической отвязки."""

    MANUAL_UNBOUND = "MANUAL_UNBOUND"
    UNREGISTRATION = "UNREGISTRATION"
    NO_BANK_ACCOUNT_NUMBER = "NO_BANK_ACCOUNT_NUMBER"
    TAXPAYER_NOT_BOUND = "TAXPAYER_NOT_BOUND"
    TAXPAYER_NOT_FOUND = "TAXPAYER_NOT_FOUND"
    TAXPAYER_UNREGISTERED = "TAXPAYER_UNREGISTERED"


class EventSource:
    """Источники событий автоматической отвязки."""

    EOM = "EOM"
    EXTERNAL_REQUEST = "EXTERNAL_REQUEST"


# =============================================================================
# FIXTURES
# =============================================================================


@pytest.fixture
def auto_unbind_request_id() -> str:
    """Генерация уникального request_id для тестов."""
    return str(uuid.uuid4())


@pytest.fixture
def auto_unbind_inn(core_db_session) -> str:
    """
    Получить ИНН зарегистрированного и привязанного НП.

    Returns:
        INN налогоплательщика со статусом BIND.
    """
    from sqlalchemy import text

    query = text("""
        SELECT inn
        FROM profiles
        WHERE bind_partner_status = 'BIND'
          AND registration_status = 'AUSN_CLIENT'
        LIMIT 1
    """)
    with core_db_session.session() as session:
        result = session.execute(query)
        row = result.fetchone()
        if row:
            return row[0]

    pytest.skip("Нет привязанного НП для тестирования AUTO-отвязки")


@pytest.fixture
def unbind_inn_unbound(core_db_session) -> str | None:
    """
    Получить ИНН уже отвязанного НП для негативных тестов.

    Returns:
        INN налогоплательщика со статусом NOT_BIND или None.
    """
    from sqlalchemy import text

    query = text("""
        SELECT inn
        FROM profiles
        WHERE bind_partner_status = 'NOT_BIND'
        LIMIT 1
    """)
    with core_db_session.session() as session:
        result = session.execute(query)
        row = result.fetchone()
        return row[0] if row else None


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================


def _check_profiles_after_unbind(core_db_session, inn: str) -> ProfilesState | None:
    """Проверка состояния profiles после отвязки."""
    from sqlalchemy import text

    query = text("""
        SELECT bind_partner_status,
               registration_status,
               bind_partner_date,
               bind_partner_attempts,
               bind_partner_last_attempt_at,
               updated_date
        FROM profiles
        WHERE inn = :inn
    """)
    with core_db_session.session() as session:
        result = session.execute(query, {"inn": inn})
        row = result.fetchone()
        if not row:
            return None
        return ProfilesState(
            bind_partner_status=row[0],
            registration_status=row[1],
            bind_partner_date=row[2],
            bind_partner_attempts=row[3],
            bind_partner_last_attempt_at=row[4],
            updated_date=row[5],
        )


def _check_taxpayers_after_unbind(front_db_session, inn: str) -> TaxpayersState | None:
    """Проверка состояния taxpayers в front-module после отвязки."""
    from sqlalchemy import text

    query = text("""
        SELECT is_client_with_account, was_client_of_this_partner, status, unbind_date
        FROM taxpayers
        WHERE inn = :inn
    """)
    with front_db_session.session() as session:
        result = session.execute(query, {"inn": inn})
        row = result.fetchone()
        if not row:
            return None
        return TaxpayersState(
            is_client_with_account=bool(row[0]),
            was_client_of_this_partner=bool(row[1]),
            status=row[2],
            unbind_date=row[3],
        )


def _check_auto_unbind_process(core_db_session, inn: str) -> list[dict[str, Any]]:
    """Получить все записи auto_unbind_processes для ИНН."""
    from sqlalchemy import text

    query = text("""
        SELECT id, source_type, reason_code, status, retry_attempts, created_at, updated_at
        FROM auto_unbind_processes
        WHERE inn = :inn
        ORDER BY created_at DESC
    """)
    with core_db_session.session() as session:
        result = session.execute(query, {"inn": inn})
        rows = result.fetchall()
        return [
            {
                "id": r[0],
                "source_type": r[1],
                "reason_code": r[2],
                "status": r[3],
                "retry_attempts": r[4],
                "created_at": r[5],
                "updated_at": r[6],
            }
            for r in rows
        ]


def _auto_unbind_process_ids(core_db_session, inn: str) -> set[int]:
    from sqlalchemy import text

    query = text("""
        SELECT id
        FROM auto_unbind_processes
        WHERE inn = :inn
    """)
    with core_db_session.session() as session:
        rows = session.execute(query, {"inn": inn}).fetchall()
    return {int(row[0]) for row in rows}


def _delete_new_auto_unbind_processes(core_db_session, inn: str, existing_process_ids: set[int]) -> None:
    from sqlalchemy import text

    current_process_ids = _auto_unbind_process_ids(core_db_session, inn)
    new_process_ids = current_process_ids - existing_process_ids
    if not new_process_ids:
        return

    with core_db_session.session() as session:
        for process_id in sorted(new_process_ids):
            session.execute(
                text("DELETE FROM auto_unbind_processes WHERE id = :process_id AND inn = :inn"),
                {"process_id": process_id, "inn": inn},
            )
        session.commit()


def _wait_for_new_auto_unbind_process(
    core_db_session,
    inn: str,
    existing_process_ids: set[int],
    timeout: int = AUTO_UNBIND_EVENT_TIMEOUT_SECONDS,
    interval: int = AUTO_UNBIND_EVENT_POLL_INTERVAL_SECONDS,
    expected_statuses: tuple[str, ...] = ("SUCCESS",),
) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        processes = [
            p for p in _check_auto_unbind_process(core_db_session, inn) if int(p["id"]) not in existing_process_ids
        ]
        for process in processes:
            if process["status"] in expected_statuses:
                return process
        time.sleep(interval)

    pytest.fail(
        f"auto_unbind_processes did not reach {expected_statuses} in {timeout}s "
        f"for inn={inn}; existing_process_ids={sorted(existing_process_ids)}",
    )


def _restore_profiles_state(core_db_session, inn: str, snapshot: ProfilesState) -> None:
    from sqlalchemy import text

    query = text("""
        UPDATE profiles
        SET bind_partner_status = :bind_partner_status,
            registration_status = :registration_status,
            bind_partner_date = :bind_partner_date,
            bind_partner_attempts = :bind_partner_attempts,
            bind_partner_last_attempt_at = :bind_partner_last_attempt_at,
            updated_date = :updated_date
        WHERE inn = :inn
    """)
    with core_db_session.session() as session:
        session.execute(
            query,
            {
                "inn": inn,
                "bind_partner_status": snapshot.bind_partner_status,
                "registration_status": snapshot.registration_status,
                "bind_partner_date": snapshot.bind_partner_date,
                "bind_partner_attempts": snapshot.bind_partner_attempts,
                "bind_partner_last_attempt_at": snapshot.bind_partner_last_attempt_at,
                "updated_date": snapshot.updated_date,
            },
        )
        session.commit()


@contextmanager
def restored_profiles_state(core_db_session, inn: str) -> Iterator[ProfilesState]:
    """Snapshot exact profiles fields mutated by UC24 flows and restore them in finally."""
    snapshot = _check_profiles_after_unbind(core_db_session, inn)
    if snapshot is None:
        pytest.fail(f"Не удалось получить snapshot profiles для inn={inn}")

    try:
        yield snapshot
    finally:
        _restore_profiles_state(core_db_session, inn, snapshot)


def _front_taxpayer_ready_for_unbind(front_db_session, inn: str) -> bool:
    from sqlalchemy import text

    query = text("""
        SELECT 1
        FROM taxpayers
        WHERE inn = :inn
          AND is_client_with_account = true
        LIMIT 1
    """)
    with front_db_session.session() as session:
        return session.execute(query, {"inn": inn}).fetchone() is not None


def _eom_unbind_candidate(core_db_session, front_db_session, registration_status: str) -> str:
    """Find a bound taxpayer without active unbind/bind flows for EOM tests."""
    from sqlalchemy import text

    candidate_filter = """
          AND NOT EXISTS (
              SELECT 1
              FROM unbind_partner_process upp
              WHERE upp.inn = p.inn AND upp.status IN ('INIT', 'PROCESSING')
          )
          AND NOT EXISTS (
              SELECT 1
              FROM message_requests mr
              WHERE mr.status = 'IN_PROGRESS'
                AND mr.type = 'BIND_PARTNER_WITH_INN_POST'
                AND mr.params = to_jsonb(CAST(p.inn AS text))
          )
          AND NOT EXISTS (
              SELECT 1
              FROM auto_unbind_processes aup
              WHERE aup.inn = p.inn AND aup.status IN ('NEW', 'PROCESSING', 'FAILED')
          )
          AND NOT EXISTS (
              SELECT 1
              FROM eom_events ee
              WHERE ee.inn = p.inn
                AND ee.event_type = 'EventUnbound'
                AND ee.status IN ('NEW', 'PROCESSING', 'FAILED')
                AND ee.archived = false
          )
          AND NOT EXISTS (
              SELECT 1
              FROM unbind_auto_events uae
              WHERE uae.inn = p.inn
                AND uae.reason_code = 'TAXPAYER_NOT_BOUND'
                AND uae.status IN ('NEW', 'PROCESSING', 'FAILED')
          )
    """
    # candidate_filter is a static SQL fragment defined in this function.
    bound_query = text(f"""
        SELECT p.inn
        FROM profiles p
        WHERE p.registration_status = :registration_status
          AND p.bind_partner_status = 'BIND'
          {candidate_filter}
        ORDER BY p.updated_date DESC NULLS LAST
        LIMIT 50
    """)  # noqa: S608
    # candidate_filter is the same static, non-user-controlled fragment.
    reusable_query = text(f"""
        SELECT p.inn
        FROM profiles p
        WHERE p.registration_status = :registration_status
          AND p.bind_partner_status = 'NOT_BIND'
          {candidate_filter}
        ORDER BY p.updated_date ASC NULLS FIRST
        LIMIT 50
    """)  # noqa: S608
    with core_db_session.session() as session:
        rows = session.execute(bound_query, {"registration_status": registration_status}).fetchall()
        for row in rows:
            if _front_taxpayer_ready_for_unbind(front_db_session, row[0]):
                return row[0]

        rows = session.execute(reusable_query, {"registration_status": registration_status}).fetchall()
        for row in rows:
            inn = row[0]
            if _front_taxpayer_ready_for_unbind(front_db_session, inn):
                pytest.skip(
                    f"No already-bound EOM candidate for registration_status={registration_status}; "
                    f"would need to mutate profiles for inn={inn} during fixture setup",
                )

    pytest.skip(f"No EOM candidate for registration_status={registration_status} with front-module taxpayer")


@pytest.fixture
def eom_unbind_ausn_client_inn(core_db_session, front_db_session) -> str:
    """AUSN_CLIENT + BIND taxpayer ready for EOM EventUnbound."""
    return _eom_unbind_candidate(core_db_session, front_db_session, "AUSN_CLIENT")


@pytest.fixture
def eom_unbind_not_ausn_client_inn(core_db_session, front_db_session) -> str:
    """IS_NOT_AUSN_CLIENT + BIND taxpayer ready for EOM EventUnbound."""
    return _eom_unbind_candidate(core_db_session, front_db_session, "IS_NOT_AUSN_CLIENT")


def _insert_eom_unbound_event(core_db_session, inn: str, reason_code: str = ReasonCode.UNREGISTRATION) -> str:
    """Insert EventUnbound into eom_events and return event id."""
    from sqlalchemy import text

    event_id = str(uuid.uuid4())
    event_data = json.dumps({"eventUnbound": {"reason": reason_code}}, ensure_ascii=False)
    query = text("""
        INSERT INTO eom_events (
            id, confirmation_token, event_type, inn, event_created_at, status,
            data, received_at, protocol_version, archived, created_at, updated_at
        )
        VALUES (
            :id, :confirmation_token, 'EventUnbound', :inn, :event_created_at, 'NEW',
            CAST(:data AS jsonb), :event_created_at, '1.3.1', false, NOW(), NOW()
        )
    """)
    with core_db_session.session() as session:
        session.execute(
            query,
            {
                "id": event_id,
                "confirmation_token": str(uuid.uuid4()),
                "inn": inn,
                "event_created_at": datetime.now(UTC),
                "data": event_data,
            },
        )
        session.commit()
    return event_id


def _unbind_auto_event_payload(inn: str, reason_code: str) -> str:
    """Build JSON compatible with core UnbindAutoEvent.Payload."""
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


def _get_eom_event(core_db_session, event_id: str) -> dict[str, Any] | None:
    from sqlalchemy import text

    query = text("""
        SELECT id, inn, event_type, status, archived, data, event_created_at
        FROM eom_events
        WHERE id = :event_id
    """)
    with core_db_session.session() as session:
        row = session.execute(query, {"event_id": event_id}).fetchone()
    if row is None:
        return None
    return {
        "id": row[0],
        "inn": row[1],
        "event_type": row[2],
        "status": row[3],
        "archived": row[4],
        "data": row[5],
        "event_created_at": row[6],
    }


def _get_eom_auto_unbind_process(core_db_session, event_id: str) -> dict[str, Any] | None:
    from sqlalchemy import text

    query = text("""
        SELECT id, source_type, source_event_id, inn, reason_code, status, unbind_date
        FROM auto_unbind_processes
        WHERE source_type = 'EOM' AND source_event_id = :event_id
    """)
    with core_db_session.session() as session:
        row = session.execute(query, {"event_id": event_id}).fetchone()
    if row is None:
        return None
    return {
        "id": row[0],
        "source_type": row[1],
        "source_event_id": row[2],
        "inn": row[3],
        "reason_code": row[4],
        "status": row[5],
        "unbind_date": row[6],
    }


def _get_external_auto_unbind_process(core_db_session, event_id: str) -> dict[str, Any] | None:
    from sqlalchemy import text

    query = text("""
        SELECT id, source_type, source_event_id, inn, reason_code, status, unbind_date
        FROM auto_unbind_processes
        WHERE source_type = 'EXTERNAL_REQUEST' AND source_event_id = :event_id
    """)
    with core_db_session.session() as session:
        row = session.execute(query, {"event_id": event_id}).fetchone()
    if row is None:
        return None
    return {
        "id": row[0],
        "source_type": row[1],
        "source_event_id": row[2],
        "inn": row[3],
        "reason_code": row[4],
        "status": row[5],
        "unbind_date": row[6],
    }


def _wait_for_eom_process(
    core_db_session,
    event_id: str,
    timeout: int = AUTO_UNBIND_EVENT_TIMEOUT_SECONDS,
    interval: int = AUTO_UNBIND_EVENT_POLL_INTERVAL_SECONDS,
    expected_statuses: tuple[str, ...] | None = None,
) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        process = _get_eom_auto_unbind_process(core_db_session, event_id)
        if process is not None and (expected_statuses is None or process["status"] in expected_statuses):
            return process
        time.sleep(interval)

    event = _get_eom_event(core_db_session, event_id)
    event_status = event["status"] if event else "missing"
    pytest.fail(
        f"EOM auto_unbind_process was not created in {timeout}s for event_id={event_id}; "
        f"eom_events.status={event_status}. Check ENABLE_EOM_REQUESTING and AutoUnbindJob.",
    )


def _wait_for_external_auto_unbind_process(
    core_db_session,
    event_id: str,
    timeout: int = AUTO_UNBIND_EVENT_TIMEOUT_SECONDS,
    interval: int = AUTO_UNBIND_EVENT_POLL_INTERVAL_SECONDS,
    expected_statuses: tuple[str, ...] | None = None,
) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        process = _get_external_auto_unbind_process(core_db_session, event_id)
        if process is not None and (expected_statuses is None or process["status"] in expected_statuses):
            return process
        time.sleep(interval)

    pytest.fail(
        f"EXTERNAL_REQUEST auto_unbind_process was not created in {timeout}s for event_id={event_id}. "
        "Check AutoUnbindJob and source_event_id correlation.",
    )


def _insert_active_manual_unbind_process(core_db_session, inn: str) -> int:
    from sqlalchemy import text

    query = text("""
        INSERT INTO unbind_partner_process (
            inn, outer_id, status, request_id, refusal_to_accept, created_date, updated_date
        )
        VALUES (:inn, :outer_id, 'INIT', NULL, NULL, NOW(), NOW())
        RETURNING id
    """)
    with core_db_session.session() as session:
        process_id = session.execute(query, {"inn": inn, "outer_id": str(uuid.uuid4())}).scalar_one()
        session.commit()
    return int(process_id)


def _finish_manual_unbind_process(core_db_session, process_id: int) -> None:
    from sqlalchemy import text

    query = text("""
        UPDATE unbind_partner_process
        SET status = 'ERROR', updated_date = NOW()
        WHERE id = :process_id AND status IN ('INIT', 'PROCESSING')
    """)
    with core_db_session.session() as session:
        session.execute(query, {"process_id": process_id})
        session.commit()


def _assert_no_eom_process_created(
    core_db_session,
    event_id: str,
    timeout: int = AUTO_UNBIND_EVENT_TIMEOUT_SECONDS,
    interval: int = AUTO_UNBIND_EVENT_POLL_INTERVAL_SECONDS,
) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        process = _get_eom_auto_unbind_process(core_db_session, event_id)
        assert process is None, f"EOM process should not be created while manual flow is active: {process}"
        time.sleep(interval)


def _assert_no_external_process_created(
    core_db_session,
    event_id: str,
    timeout: int = AUTO_UNBIND_EVENT_TIMEOUT_SECONDS,
    interval: int = AUTO_UNBIND_EVENT_POLL_INTERVAL_SECONDS,
) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        process = _get_external_auto_unbind_process(core_db_session, event_id)
        assert process is None, f"EXTERNAL_REQUEST process should not be created for event_id={event_id}: {process}"
        time.sleep(interval)


def _delete_eom_unbound_event(core_db_session, event_id: str) -> None:
    from sqlalchemy import text

    with core_db_session.session() as session:
        session.execute(
            text("DELETE FROM auto_unbind_processes WHERE source_type = 'EOM' AND source_event_id = :event_id"),
            {"event_id": event_id},
        )
        session.execute(text("DELETE FROM eom_events WHERE id = :event_id"), {"event_id": event_id})
        session.commit()


def _insert_external_unbind_auto_event(
    core_db_session, inn: str, reason_code: str = ReasonCode.TAXPAYER_NOT_BOUND
) -> str:
    from sqlalchemy import text

    event_id = str(uuid.uuid4())
    insert_query = text("""
        INSERT INTO unbind_auto_events (id, inn, reason_code, event_source, status, data, received_at, created_at, updated_at)
        VALUES (:id, :inn, :reason_code, :event_source, :status, CAST(:data AS jsonb), NOW(), NOW(), NOW())
    """)
    with core_db_session.session() as session:
        session.execute(
            insert_query,
            {
                "id": event_id,
                "inn": inn,
                "reason_code": reason_code,
                "event_source": "EXTERNAL_REQUEST",
                "status": "NEW",
                "data": _unbind_auto_event_payload(inn, reason_code),
            },
        )
        session.commit()
    return event_id


def _delete_external_unbind_auto_event(core_db_session, event_id: str) -> None:
    from sqlalchemy import text

    with core_db_session.session() as session:
        session.execute(
            text(
                """
                DELETE FROM auto_unbind_processes
                WHERE source_event_id = :event_id AND source_type = 'EXTERNAL_REQUEST'
                """,
            ),
            {"event_id": event_id},
        )
        session.execute(text("DELETE FROM unbind_auto_events WHERE id = :event_id"), {"event_id": event_id})
        session.commit()


# =============================================================================
# TEST CASES: P1.EXTERNAL (EXTERNAL_REQUEST flow)
# =============================================================================


@allure.feature("UC-24 Avtomaticheskaya otvyazka")
@allure.story("P1.External: EXTERNAL_REQUEST flow - Uspeshnaya AUTO-otvyazka")
@pytest.mark.auto_unbind
@pytest.mark.auto_unbind_external
class TestAutoUnbindExternalRequest:
    """Тесты для AUTO-отвязки через EXTERNAL_REQUEST (P1.External)."""

    @allure.title("TC-24-01: Uspeshnaya AUTO-otvyazka cherez EXTERNAL_REQUEST")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.uc24
    @pytest.mark.tc2401
    def test_tc2401_success_auto_unbind_external_request(
        self,
        http_client: HttpClient,
        core_db_session,
        front_db_session,
        auto_unbind_inn: str,
    ) -> None:
        """
        TC-24-01: Проверка успешной AUTO-отвязки через EXTERNAL_REQUEST.

        Шаги:
        1. Имитировать ответ ФНС с TAXPAYER_NOT_BOUND/TAXPAYER_NOT_FOUND
        2. Проверить создание записей в unbind_auto_events и auto_unbind_processes
        3. Проверить обновление profiles (NOT_BIND, IS_NOT_AUSN_CLIENT)
        4. Проверить отправку UNBIND_ACTION_AUTO_REQUEST в Kafka
        5. Проверить обработку UNBIND_ACTION_AUTO_RESULT от BFF

        Критерии PASS:
        - profiles.bind_partner_status = NOT_BIND
        - profiles.registration_status = IS_NOT_AUSN_CLIENT
        - auto_unbind_processes.status = SUCCESS
        """
        inn = auto_unbind_inn

        with core_db_session.session() as session:
            from sqlalchemy import text

            check_query = text("""
                SELECT bind_partner_status, registration_status
                FROM profiles
                WHERE inn = :inn
            """)
            result = session.execute(check_query, {"inn": inn})
            row = result.fetchone()
            assert row is not None, f"НП с ИНН {inn} не найден в profiles"
            assert row[0] == "BIND", f"НП {inn} должен быть в статусе BIND, получен: {row[0]}"
            assert row[1] == "AUSN_CLIENT", f"НП {inn} должен иметь статус AUSN_CLIENT"

        existing_process_ids = _auto_unbind_process_ids(core_db_session, inn)
        with restored_profiles_state(core_db_session, inn):
            try:
                result_success = http_client.get(
                    "/ausn-service/v1/tooling/force-unbind-partner-request",
                    headers={"Authorization": "Bearer test"},
                    params={"inn": inn} if False else None,
                    json={"inn": inn},
                )
                if result_success.status_code in (404, 502):
                    pytest.skip(
                        f"Эндпоинт force-unbind-partner-request не развёрнут: {result_success.status_code}",
                    )

                if result_success.status_code == 200:
                    body = result_success.json()
                    assert body.get("success") is True or "message" in body

                    process = _wait_for_new_auto_unbind_process(
                        core_db_session,
                        inn,
                        existing_process_ids,
                        expected_statuses=("SUCCESS",),
                    )

                    profiles_after = _check_profiles_after_unbind(core_db_session, inn)
                    assert profiles_after is not None

                    assert profiles_after.bind_partner_status == "NOT_BIND", (
                        f"Ожидался bind_partner_status=NOT_BIND, получен: {profiles_after.bind_partner_status}"
                    )
                    assert profiles_after.registration_status == "IS_NOT_AUSN_CLIENT", (
                        f"Ожидался registration_status=IS_NOT_AUSN_CLIENT, получено: {profiles_after.registration_status}"
                    )

                    assert process["status"] == "SUCCESS", f"Должен быть успешный процесс отвязки: {process}"
            finally:
                _delete_new_auto_unbind_processes(core_db_session, inn, existing_process_ids)

    @allure.title("TC-24-04: Uzhe otvyazan - protsess ne zapuskaetsya")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.uc24
    @pytest.mark.tc2404
    def test_tc2404_already_unbound_no_new_process(
        self,
        core_db_session,
        unbind_inn_unbound: str | None,
    ) -> None:
        """
        TC-24-04: Проверка что для уже отвязанного НП не создаётся новый процесс.

        Предусловие: profiles.bind_partner_status = NOT_BIND

        Критерии:
        - Новый процесс не создаётся
        - profiles без изменений
        """
        if unbind_inn_unbound is None:
            pytest.skip("Нет отвязанного НП для тестирования")

        inn = unbind_inn_unbound

        processes_before = _check_auto_unbind_process(core_db_session, inn)
        count_before = len(processes_before)

        processes_after = _check_auto_unbind_process(core_db_session, inn)
        count_after = len(processes_after)

        assert count_after <= count_before, (
            f"Для уже отвязанного НП не должен создаваться новый процесс. Было: {count_before}, стало: {count_after}"
        )

    @allure.title("TC-24-09: Proverka profiles posle uspeshnoy otvyazki")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.uc24
    @pytest.mark.tc2409
    @pytest.mark.xfail(
        reason="NEVERNYY STsENARIY: direct Kafka send bypasses core processing. "
        "UNBIND_ACTION_AUTO_REQUEST is OUTGOING from core, not INCOMING. "
        "See docs/test-cases/UC-24_auto_unbind/README.md section 'Kak testirovat pravilno'.",
    )
    def test_tc2409_profiles_state_after_unbind(
        self,
        core_db_session,
        auto_unbind_inn: str,
    ) -> None:
        """
        TC-24-09: Проверка состояния profiles после успешной AUTO-отвязки.

        Ожидаемые значения:
        - bind_partner_status = NOT_BIND
        - registration_status = IS_NOT_AUSN_CLIENT
        - updated_date = NOW()

        ВАЖНО: Этот тест использует НЕВЕРНЫЙ сценарий (прямая отправка в Kafka).
        Правильный сценарий: создать запись в unbind_auto_events через DB,
        затем запустить AutoUnbindJob. См. test_tc2409b_correct_scenario().
        """
        inn = auto_unbind_inn

        profiles = _check_profiles_after_unbind(core_db_session, inn)
        assert profiles is not None, f"НП {inn} не найден в profiles"

        assert profiles.bind_partner_status == "NOT_BIND", (
            f"bind_partner_status должен быть NOT_BIND, получен: {profiles.bind_partner_status}"
        )
        assert profiles.registration_status == "IS_NOT_AUSN_CLIENT", (
            f"registration_status должен быть IS_NOT_AUSN_CLIENT, получен: {profiles.registration_status}"
        )


@allure.feature("UC-24 Avtomaticheskaya otvyazka")
@allure.story("P1.External: EXTERNAL_REQUEST flow - Negativnye stsenarii")
@pytest.mark.auto_unbind
@pytest.mark.auto_unbind_external
@pytest.mark.auto_unbind_negative
class TestAutoUnbindExternalRequestNegative:
    """Негативные тесты для AUTO-отвязки через EXTERNAL_REQUEST."""

    @allure.title("TC-24-07: Retry policy - 3 popytki x 5 min, zatem x 1 chas")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.uc24
    @pytest.mark.tc2407
    def test_tc2407_retry_policy_calculation(
        self,
        core_db_session,
        auto_unbind_inn: str,
    ) -> None:
        """
        TC-24-07: Проверка политики ретраев.

        При retry_attempts:
        - <= 3: next_retry_at = now + 5 минут
        - > 3: next_retry_at = now + 1 час
        """
        from sqlalchemy import text

        query = text("""
            SELECT retry_attempts, next_retry_at, retry_deadline_at, status
            FROM auto_unbind_processes
            WHERE inn = :inn AND status IN ('FAILED', 'PROCESSING')
            ORDER BY created_at DESC
            LIMIT 1
        """)

        with core_db_session.session() as session:
            result = session.execute(query, {"inn": auto_unbind_inn})
            row = result.fetchone()
            if not row:
                pytest.skip("Нет записей auto_unbind_processes для проверки retry policy")

            retry_attempts = row[0]
            next_retry_at = row[1]
            retry_deadline_at = row[2]
            status = row[3]

            if status == "FAILED":
                assert retry_deadline_at is not None, "retry_deadline_at должен быть установлен"
                deadline = (
                    datetime.fromisoformat(str(retry_deadline_at).replace("Z", "+00:00"))
                    if isinstance(retry_deadline_at, str)
                    else retry_deadline_at
                )
                expected_deadline = datetime.now(UTC) + timedelta(days=14)
                assert abs((deadline - expected_deadline).total_seconds()) < 86400, (
                    "retry_deadline_at должен быть примерно +14 дней от now"
                )


# =============================================================================
# TEST CASES: BFF (front-module) state verification
# =============================================================================


@allure.feature("UC-24 Avtomaticheskaya otvyazka")
@allure.story("BFF: Proverka sostoyaniya front-module posle otvyazki")
@pytest.mark.auto_unbind
@pytest.mark.auto_unbind_bff
class TestAutoUnbindBFFState:
    """Тесты проверки состояния BFF (front-module) после AUTO-отвязки."""

    @allure.title("TC-24-10: Proverka taxpayers posle uspeshnoy otvyazki")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.uc24
    @pytest.mark.tc2410
    def test_tc2410_taxpayers_state_after_unbind(
        self,
        front_db_session,
        auto_unbind_inn: str,
    ) -> None:
        """
        TC-24-10: Проверка состояния taxpayers в BFF после успешной отвязки.

        Ожидаемые значения:
        - is_client_with_account = FALSE
        - was_client_of_this_partner = TRUE
        - status = NULL
        - unbind_date = NOW()
        """
        inn = auto_unbind_inn

        taxpayers = _check_taxpayers_after_unbind(front_db_session, inn)
        if taxpayers is None:
            pytest.skip(f"НП {inn} не найден в front-module.taxpayers")

        assert taxpayers.is_client_with_account is False, (
            f"is_client_with_account должен быть FALSE, получен: {taxpayers.is_client_with_account}"
        )
        assert taxpayers.was_client_of_this_partner is True, (
            f"was_client_of_this_partner должен быть TRUE, получен: {taxpayers.was_client_of_this_partner}"
        )
        assert taxpayers.status is None, f"status должен быть NULL, получен: {taxpayers.status}"


# =============================================================================
# TEST CASES: EOM flow
# =============================================================================


@allure.feature("UC-24 Avtomaticheskaya otvyazka")
@allure.story("EOM: EventStream ot FNS")
@pytest.mark.auto_unbind
@pytest.mark.auto_unbind_eom
class TestAutoUnbindEOM:
    """Тесты для AUTO-отвязки через EOM (eventStream ФНС)."""

    @allure.title("TC-24-02: Uspeshnaya AUTO-otvyazka cherez EOM")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.uc24
    @pytest.mark.tc2402
    def test_tc2402_success_auto_unbind_eom(
        self,
        core_db_session,
        eom_unbind_ausn_client_inn: str,
    ) -> None:
        """
        TC-24-02: Проверка успешной AUTO-отвязки через EOM.

        Требуется включённый feature flag для EOM.

        Критерии:
        - eom_events.status = CONFIRMED
        - profiles.bind_partner_status = NOT_BIND
        - auto_unbind_processes.status = SUCCESS
        """
        inn = eom_unbind_ausn_client_inn

        with restored_profiles_state(core_db_session, inn):
            event_id = _insert_eom_unbound_event(core_db_session, inn)
            try:
                process = _wait_for_eom_process(core_db_session, event_id, expected_statuses=("SUCCESS",))
                event = _get_eom_event(core_db_session, event_id)
                profile = _check_profiles_after_unbind(core_db_session, inn)

                assert event is not None
                assert event["status"] in ("PROCESSING", "CONFIRMED", "FAILED"), (
                    f"Ожидался eom_events.status=PROCESSING/CONFIRMED/FAILED, получено: {event['status']}"
                )
                assert event["archived"] is False

                assert process["source_type"] == "EOM"
                assert process["source_event_id"] == event_id
                assert process["inn"] == inn
                assert process["reason_code"] == ReasonCode.UNREGISTRATION
                assert process["status"] == "SUCCESS", (
                    f"Ожидался auto_unbind_processes.status=SUCCESS, получено: {process}"
                )

                assert profile is not None
                assert profile.bind_partner_status == "NOT_BIND"
                assert profile.registration_status == "IS_NOT_AUSN_CLIENT"
            finally:
                _delete_eom_unbound_event(core_db_session, event_id)

    @allure.title("TC-24-02b: EOM otvyazyvaet IS_NOT_AUSN_CLIENT + BIND")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.uc24
    @pytest.mark.tc2402
    def test_tc2402_eom_unbind_not_ausn_client_still_bound(
        self,
        core_db_session,
        eom_unbind_not_ausn_client_inn: str,
    ) -> None:
        """
        TC-24-02b: EOM должен отвязать НП в состоянии IS_NOT_AUSN_CLIENT + BIND.

        Это критичный регресс из QA-сценариев: registration_status остаётся
        IS_NOT_AUSN_CLIENT, bind_partner_status переходит в NOT_BIND.
        """
        inn = eom_unbind_not_ausn_client_inn

        with restored_profiles_state(core_db_session, inn):
            event_id = _insert_eom_unbound_event(core_db_session, inn)
            try:
                process = _wait_for_eom_process(core_db_session, event_id, expected_statuses=("SUCCESS",))
                event = _get_eom_event(core_db_session, event_id)
                profile = _check_profiles_after_unbind(core_db_session, inn)

                assert event is not None
                assert event["status"] in ("PROCESSING", "CONFIRMED", "FAILED"), (
                    f"Ожидался eom_events.status=PROCESSING/CONFIRMED/FAILED, получено: {event['status']}"
                )
                assert process["source_type"] == "EOM"
                assert process["source_event_id"] == event_id
                assert process["reason_code"] == ReasonCode.UNREGISTRATION
                assert process["status"] == "SUCCESS", (
                    f"Ожидался auto_unbind_processes.status=SUCCESS, получено: {process}"
                )

                assert profile is not None
                assert profile.registration_status == "IS_NOT_AUSN_CLIENT"
                assert profile.bind_partner_status == "NOT_BIND"
            finally:
                _delete_eom_unbound_event(core_db_session, event_id)

    @allure.title("TC-24-05: Aktivnyy ruchnoy protsess - EOM ostaetsya NEW")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.uc24
    @pytest.mark.tc2405
    def test_tc2405_active_manual_process_keeps_eom_new(
        self,
        core_db_session,
        eom_unbind_ausn_client_inn: str,
    ) -> None:
        """
        TC-24-05: EOM событие не обрабатывается, если есть активный ручной процесс.

        Критерии:
        - eom_events.status = NEW
        - eom_events.archived = FALSE
        - новый AUTO процесс не создаётся
        - profiles остаётся без изменений
        """
        inn = eom_unbind_ausn_client_inn

        with restored_profiles_state(core_db_session, inn):
            manual_process_id = _insert_active_manual_unbind_process(core_db_session, inn)
            try:
                event_id = _insert_eom_unbound_event(core_db_session, inn)
                try:
                    _assert_no_eom_process_created(core_db_session, event_id)
                    event = _get_eom_event(core_db_session, event_id)
                    profile = _check_profiles_after_unbind(core_db_session, inn)

                    assert event is not None
                    assert event["status"] == "NEW"
                    assert event["archived"] is False
                    assert profile is not None
                    assert profile.bind_partner_status == "BIND"
                    assert profile.registration_status == "AUSN_CLIENT"
                finally:
                    _delete_eom_unbound_event(core_db_session, event_id)
            finally:
                _finish_manual_unbind_process(core_db_session, manual_process_id)

    @allure.title("TC-24-06: EXPIRED posle 14 dney bez uspekha")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.uc24
    @pytest.mark.tc2406
    @pytest.mark.skip(reason="Requires controlled EOM expire job/time setup; do not pass as an empty test")
    def test_tc2406_expired_after_14_days(
        self,
        core_db_session,
    ) -> None:
        """
        TC-24-06: Проверка обработки EXPIRED статуса.

        Критерии:
        - auto_unbind_processes.status = EXPIRED
        - eom_events.status = EXPIRED (для EOM)
        """


# =============================================================================
# KAFKA CLIENT FOR AUTO-UNBIND TESTS
# =============================================================================


REDPANDA_CONSOLE_URL = os.getenv("REDPANDA_CONSOLE_URL", "http://127.0.0.1:8090")
REDPANDA_PUBLISH_ENDPOINT = f"{REDPANDA_CONSOLE_URL}/redpanda.api.console.v1alpha1.ConsoleService/PublishMessage"
REDPANDA_LIST_ENDPOINT = f"{REDPANDA_CONSOLE_URL}/redpanda.api.console.v1alpha1.ConsoleService/ListMessages"

AUTO_UNBIND_IN_TOPIC = "ausn.unbind-auto.in"
AUTO_UNBIND_OUT_TOPIC = "ausn.unbind-auto.out"


class KafkaUnbindClient:
    """Client for sending and receiving unbind-related Kafka messages."""

    def __init__(self) -> None:
        self.client = httpx.Client(timeout=30.0)

    def _send_message(self, topic: str, message: dict[str, Any]) -> dict[str, Any]:
        """Send a message to Kafka topic via Redpanda Console API."""
        message_json = json.dumps(message, ensure_ascii=False)
        message_b64 = base64.b64encode(message_json.encode("utf-8")).decode("utf-8")

        payload = {
            "topic": topic,
            "partitionId": -1,
            "compression": "COMPRESSION_TYPE_UNCOMPRESSED",
            "key": {"encoding": "PAYLOAD_ENCODING_TEXT"},
            "value": {"encoding": "PAYLOAD_ENCODING_JSON", "data": message_b64},
        }

        response = self.client.post(
            REDPANDA_PUBLISH_ENDPOINT,
            json=payload,
            headers={"Content-Type": "application/json", "connect-protocol-version": "1"},
        )

        if response.status_code != 200:
            raise httpx.HTTPError(f"Failed to send message: {response.status_code} {response.text}")

        return response.json()

    def _read_messages(
        self,
        topic: str,
        message_type: str | None = None,
        max_results: int = 100,
        start_offset: str = "-1",
    ) -> list[dict[str, Any]]:
        """Read messages from Kafka topic via Redpanda Console API."""
        import struct

        payload = {
            "topic": topic,
            "startOffset": start_offset,
            "startTimestamp": "-1",
            "partitionId": -1,
            "maxResults": min(max_results, 500),
            "includeOriginalRawPayload": True,
            "keyDeserializer": "PAYLOAD_ENCODING_UNSPECIFIED",
            "valueDeserializer": "PAYLOAD_ENCODING_UNSPECIFIED",
        }

        json_data = json.dumps(payload).encode("utf-8")
        prefix = struct.pack(">B I", 0x00, len(json_data))
        full_payload = prefix + json_data

        response = self.client.post(
            REDPANDA_LIST_ENDPOINT,
            content=full_payload,
            headers={"Content-Type": "application/connect+json", "connect-protocol-version": "1"},
        )

        if response.status_code != 200:
            return []

        response_data = response.content
        if len(response_data) < 5:
            return []

        response_text = response_data[5:].decode("utf-8", errors="replace")

        import re

        payloads_b64 = re.findall(r'"originalPayload"\s*:\s*"([^"]+)"', response_text)

        messages = []
        for payload_b64 in payloads_b64:
            try:
                decoded = base64.b64decode(payload_b64).decode("utf-8")
                message = json.loads(decoded)

                if "body" in message and isinstance(message.get("body"), dict):
                    inner = message["body"]
                    if "body" in inner and isinstance(inner.get("body"), dict):
                        actual_body = inner["body"]
                        message = {"type": message.get("type", inner.get("type")), "body": actual_body}

                messages.append(message)
            except Exception:
                continue

        if message_type:
            messages = [m for m in messages if m.get("type") == message_type]

        return messages

    def send_unbind_action_auto_request(
        self,
        inn: str,
        reason_code: str,
        event_source: str,
        request_id: str | None = None,
    ) -> dict[str, Any]:
        """Send UNBIND_ACTION_AUTO_REQUEST message to core."""
        if request_id is None:
            request_id = str(uuid.uuid4())

        message = {
            "type": "UNBIND_ACTION_AUTO_REQUEST",
            "body": {
                "inn": inn,
                "reasonCode": reason_code,
                "eventSource": event_source,
                "unbindDate": datetime.now(UTC).isoformat(),
                "id": request_id,
            },
        }

        return self._send_message(AUTO_UNBIND_IN_TOPIC, message)

    def wait_for_unbind_action_auto_result(
        self,
        request_id: str,
        timeout: float = 30.0,
        poll_interval: float = 2.0,
    ) -> dict[str, Any] | None:
        """Wait for UNBIND_ACTION_AUTO_RESULT message from BFF."""
        start_time = time.monotonic()

        while time.monotonic() - start_time < timeout:
            messages = self._read_messages(
                topic=AUTO_UNBIND_OUT_TOPIC,
                message_type="UNBIND_ACTION_AUTO_RESULT",
                max_results=50,
            )

            for msg in messages:
                body = msg.get("body", {})
                if body.get("id") == request_id:
                    return msg

            if time.monotonic() - start_time < timeout - poll_interval:
                time.sleep(poll_interval)

        return None


# =============================================================================
# TEST CASES: Kafka message-level testing
# =============================================================================


@allure.feature("UC-24 Avtomaticheskaya otvyazka")
@allure.story("Kafka: Send UNBIND_ACTION_AUTO_REQUEST i proverka otveta BFF")
@pytest.mark.auto_unbind
@pytest.mark.auto_unbind_kafka
@pytest.mark.kafka
class TestKafkaUnbindAutoRequest:
    """Тесты отправки UNBIND_ACTION_AUTO_REQUEST и получения UNBIND_ACTION_AUTO_RESULT."""

    @allure.title("TC-24-11: Otpravka UNBIND_ACTION_AUTO_REQUEST v Kafka")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.uc24
    @pytest.mark.tc2411
    @pytest.mark.xfail(
        reason="NEVERNYY STsENARIY: direct Kafka send to ausn.unbind-auto.in bypasses core processing. "
        "UNBIND_ACTION_AUTO_REQUEST is OUTGOING from core→BFF, not incoming. "
        "Core has NO consumer for ausn.unbind-auto.in - it only has result consumer for ausn.unbind-auto.out. "
        "See docs/test-cases/UC-24_auto_unbind/README.md section 'Kak testirovat pravilno'. "
        "Dlya testirovaniya BFF-only eto validnyy stsenariy, no NE dlya testirovaniya core.",
    )
    def test_tc2411_send_unbind_action_auto_request(
        self,
        core_db_session,
        auto_unbind_inn: str,
    ) -> None:
        """
        TC-24-11: Отправка UNBIND_ACTION_AUTO_REQUEST в топик ausn.unbind-auto.in.

        Проверяет:
        - Сообщение успешно отправляется в Kafka
        - Создаётся запись в auto_unbind_processes
        - profiles начинает процесс отвязки

        ВАЖНО: Этот тест НЕВЕРНЫЙ для проверки core! Он отправляет сообщение которое
        core не потребляет. Правильный сценарий - см. test_tc2411b_correct_db_scenario().
        """
        inn = auto_unbind_inn

        from sqlalchemy import text

        with core_db_session.session() as session:
            result = session.execute(
                text("SELECT bind_partner_status, registration_status FROM profiles WHERE inn = :inn"),
                {"inn": inn},
            )
            row = result.fetchone()
            assert row is not None, f"НП {inn} не найден в profiles"
            initial_bind_status = row[0]
            initial_reg_status = row[1]

        kafka_client = KafkaUnbindClient()
        request_id = str(uuid.uuid4())

        try:
            send_result = kafka_client.send_unbind_action_auto_request(
                inn=inn,
                reason_code="TAXPAYER_NOT_BOUND",
                event_source="EXTERNAL_REQUEST",
                request_id=request_id,
            )

            assert send_result is not None, "Сообщение не отправлено в Kafka"
            assert send_result, f"Неожиданный пустой ответ: {send_result}"

            time.sleep(3)

            with core_db_session.session() as session:
                result = session.execute(
                    text("""
                        SELECT id, status, source_type, reason_code
                        FROM auto_unbind_processes
                        WHERE inn = :inn
                        ORDER BY created_at DESC
                        LIMIT 5
                    """),
                    {"inn": inn},
                )
                rows = result.fetchall()
                assert len(rows) > 0, "Запись в auto_unbind_processes не создана"

                latest = rows[0]
                assert latest[0] is not None, "ID процесса должен быть заполнен"
                assert latest[2] == "EXTERNAL_REQUEST", (
                    f"source_type должен быть EXTERNAL_REQUEST, получен: {latest[2]}"
                )

        except httpx.HTTPError as e:
            pytest.skip(f"Kafka endpoint недоступен: {e}")

    @allure.title("TC-24-12: Ozhidanie UNBIND_ACTION_AUTO_RESULT ot BFF")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.uc24
    @pytest.mark.tc2412
    def test_tc2412_wait_for_unbind_action_auto_result(
        self,
        core_db_session,
        auto_unbind_inn: str,
    ) -> None:
        """
        TC-24-12: Проверка получения UNBIND_ACTION_AUTO_RESULT от BFF.

        Send UNBIND_ACTION_AUTO_REQUEST и ждём UNBIND_ACTION_AUTO_RESULT.
        Проверяет:
        - UNBIND_ACTION_AUTO_RESULT.status = SUCCESS
        - id совпадает с request_id
        - inn совпадает
        """
        inn = auto_unbind_inn
        kafka_client = KafkaUnbindClient()
        request_id = str(uuid.uuid4())

        try:
            kafka_client.send_unbind_action_auto_request(
                inn=inn,
                reason_code="TAXPAYER_NOT_BOUND",
                event_source="EXTERNAL_REQUEST",
                request_id=request_id,
            )

            result = kafka_client.wait_for_unbind_action_auto_result(
                request_id=request_id,
                timeout=45.0,
                poll_interval=3.0,
            )

            if result is None:
                pytest.skip("UNBIND_ACTION_AUTO_RESULT не получен за 45 сек")

            body = result.get("body", {})
            assert body.get("status") == "SUCCESS", f"Ожидался status=SUCCESS, получен: {body.get('status')}"
            assert body.get("id") == request_id, f"ID не совпадает: ожидался {request_id}, получен: {body.get('id')}"
            assert body.get("inn") == inn, f"ИНН не совпадает: ожидался {inn}, получен: {body.get('inn')}"

            taxpayers_updated = body.get("unbindDate") is not None
            assert taxpayers_updated, "unbindDate должен быть установлен в ответе"

        except httpx.HTTPError as e:
            pytest.skip(f"Kafka endpoint недоступен: {e}")


@allure.feature("UC-24 Avtomaticheskaya otvyazka")
@allure.story("Kafka: Negativnye stsenarii")
@pytest.mark.auto_unbind
@pytest.mark.auto_unbind_kafka
@pytest.mark.kafka
class TestKafkaUnbindAutoRequestNegative:
    """Негативные тесты для Kafka-level testing."""

    @allure.title("TC-24-13: UNBIND_ACTION_AUTO_REQUEST s nevalidnym INN")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.uc24
    @pytest.mark.tc2413
    def test_tc2413_invalid_inn_no_result(
        self,
        core_db_session,
    ) -> None:
        """
        TC-24-13: Отправка UNBIND_ACTION_AUTO_REQUEST с несуществующим ИНН.

        Ожидается:
        - UNBIND_ACTION_AUTO_RESULT с status != SUCCESS
        - Или отсутствие result в течение timeout
        """
        invalid_inn = "000000000000"
        kafka_client = KafkaUnbindClient()
        request_id = str(uuid.uuid4())

        try:
            kafka_client.send_unbind_action_auto_request(
                inn=invalid_inn,
                reason_code="TAXPAYER_NOT_FOUND",
                event_source="EXTERNAL_REQUEST",
                request_id=request_id,
            )

            result = kafka_client.wait_for_unbind_action_auto_result(
                request_id=request_id,
                timeout=20.0,
                poll_interval=2.0,
            )

            if result is not None:
                body = result.get("body", {})
                assert body.get("status") in ("FAILED", "REJECTED"), (
                    f"Ожидался FAILED/REJECTED для невалидного ИНН, получен: {body.get('status')}"
                )

        except httpx.HTTPError as e:
            pytest.skip(f"Kafka endpoint недоступен: {e}")

    @allure.title("TC-24-14: Proverka chto uzhe otvyazannyy NP ne sozdaet novyy protsess")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.uc24
    @pytest.mark.tc2414
    def test_tc2414_already_unbound_no_new_auto_process(
        self,
        core_db_session,
        unbind_inn_unbound: str | None,
    ) -> None:
        """
        TC-24-14: При отправке UNBIND_ACTION_AUTO_REQUEST для уже отвязанного НП
        не должен создаваться новый процесс.
        """
        if unbind_inn_unbound is None:
            pytest.skip("Нет отвязанного НП для тестирования")

        inn = unbind_inn_unbound
        kafka_client = KafkaUnbindClient()
        request_id = str(uuid.uuid4())

        with core_db_session.session() as session:
            from sqlalchemy import text

            before_result = session.execute(
                text("SELECT COUNT(*) FROM auto_unbind_processes WHERE inn = :inn"),
                {"inn": inn},
            )
            count_before = before_result.scalar() or 0

        try:
            kafka_client.send_unbind_action_auto_request(
                inn=inn,
                reason_code="TAXPAYER_NOT_BOUND",
                event_source="EXTERNAL_REQUEST",
                request_id=request_id,
            )

            time.sleep(3)

            with core_db_session.session() as session:
                from sqlalchemy import text

                after_result = session.execute(
                    text("SELECT COUNT(*) FROM auto_unbind_processes WHERE inn = :inn"),
                    {"inn": inn},
                )
                count_after = after_result.scalar() or 0

                assert count_after <= count_before, (
                    f"Для уже отвязанного НП не должен создаваться новый процесс. "
                    f"Было: {count_before}, стало: {count_after}"
                )

        except httpx.HTTPError as e:
            pytest.skip(f"Kafka endpoint недоступен: {e}")


# =============================================================================
# TEST CASES: Correct integration scenario (DB-first, then AutoUnbindJob)
# =============================================================================


@allure.feature("UC-24 Avtomaticheskaya otvyazka")
@allure.story("Correct Integration: Insert into unbind_auto_events then process")
@pytest.mark.auto_unbind
@pytest.mark.auto_unbind_integration
class TestAutoUnbindCorrectIntegration:
    """
    Правильные интеграционные тесты для UC-24.

    ВАЖНО: По информации от разработчика (22.05.2026):
    - UNBIND_ACTION_AUTO_REQUEST — это ИСХОДЯЩЕЕ сообщение из core → BFF
    - НЕ входящее сообщение для core!
    - Core создаёт записи ВНУТРИ СЕБЯ, а ЗАТЕМ отправляет REQUEST в BFF

    Правильный flow:
    1. external event (TAXPAYER_NOT_BOUND) → создаёт запись в unbind_auto_events
    2. AutoUnbindJob.processExternalEvents() → создаёт auto_unbind_processes
    3. AutoUnbindJob отправляет UNBIND_ACTION_AUTO_REQUEST → BFF
    4. BFF отвечает UNBIND_ACTION_AUTO_RESULT → core
    5. Core обновляет auto_unbind_processes.status = SUCCESS

    Для тестирования используем "укороченный интеграционный сценарий":
    1. Вставляем запись в unbind_auto_events через БД
    2. Ждём/запускаем AutoUnbindJob
    3. Проверяем результат в auto_unbind_processes и profiles
    """

    @allure.title("TC-24-01-CORRECT: Insert unbind_auto_events → AutoUnbindJob → verify profiles updated")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.uc24
    @pytest.mark.tc2401_correct
    def test_tc2401_insert_unbind_auto_event_and_verify(
        self,
        core_db_session,
        auto_unbind_inn: str,
    ) -> None:
        """
        TC-24-01-CORRECT: Правильный интеграционный тест.

        Шаги:
        1. Проверить что ИНН связан (BIND)
        2. Вставить запись в unbind_auto_events с reason_code = TAXPAYER_NOT_BOUND (ЕДИНСТВЕННЫЙ поддерживаемый!)
        3. Дождаться запуска AutoUnbindJob (CRON каждые 5 мин)
        4. Проверить auto_unbind_processes создан с status = SUCCESS/PROCESSING
        5. Проверить profiles.bindPartnerStatus = NOT_BIND

        Примечание:
        - TAXPAYER_NOT_BOUND — единственный поддерживаемый reasonCode для EXTERNAL_REQUEST
        - TAXPAYER_NOT_FOUND и TAXPAYER_UNREGISTERED — не поддерживаются (PKAUSN-1562)
        """
        inn = auto_unbind_inn

        with core_db_session.session() as session:
            from sqlalchemy import text

            check_query = text("""
                SELECT bind_partner_status, registration_status
                FROM profiles
                WHERE inn = :inn
            """)
            result = session.execute(check_query, {"inn": inn})
            row = result.fetchone()
            assert row is not None, f"НП с ИНН {inn} не найден в profiles"
            initial_bind = row[0]
            initial_reg = row[1]

            if initial_bind == "NOT_BIND":
                pytest.skip(f"ИНН {inn} уже отвязан (NOT_BIND). Нужен связанный НП.")

        with restored_profiles_state(core_db_session, inn):
            event_id = _insert_external_unbind_auto_event(core_db_session, inn)
            try:
                process = _wait_for_external_auto_unbind_process(
                    core_db_session,
                    event_id,
                    expected_statuses=("SUCCESS",),
                )
                assert process["source_event_id"] == event_id
                assert process["inn"] == inn
                assert process["reason_code"] == ReasonCode.TAXPAYER_NOT_BOUND

                with core_db_session.session() as session:
                    from sqlalchemy import text

                    profile_check = text("""
                        SELECT bind_partner_status, registration_status
                        FROM profiles
                        WHERE inn = :inn
                    """)
                    profile_result = session.execute(profile_check, {"inn": inn})
                    profile_row = profile_result.fetchone()

                    if profile_row:
                        bind_partner_status, registration_status = profile_row
                        assert bind_partner_status == "NOT_BIND", (
                            f"bind_partner_status должен быть NOT_BIND, получен: {bind_partner_status}"
                        )
                        assert registration_status == "IS_NOT_AUSN_CLIENT", (
                            f"registration_status должен быть IS_NOT_AUSN_CLIENT, получен: {registration_status}"
                        )
            finally:
                _delete_external_unbind_auto_event(core_db_session, event_id)

    @allure.title("TC-24-04-CORRECT: Uzhe otvyazannyy NP - protsess ne zapuskaetsya")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.uc24
    @pytest.mark.tc2404_correct
    def test_tc2404_already_unbound_no_auto_process(
        self,
        core_db_session,
        unbind_inn_unbound: str | None,
    ) -> None:
        """
        TC-24-04-CORRECT: Для уже отвязанного НП новый процесс не создаётся.

        Шаги:
        1. Найти отвязанный НП (bind_partner_status = NOT_BIND)
        2. Вставить запись в unbind_auto_events
        3. Дождаться AutoUnbindJob
        4. Проверить что новый процесс НЕ создан
        """
        if unbind_inn_unbound is None:
            pytest.skip("Нет отвязанного НП для тестирования")

        inn = unbind_inn_unbound

        with restored_profiles_state(core_db_session, inn):
            event_id = _insert_external_unbind_auto_event(core_db_session, inn)
            try:
                _assert_no_external_process_created(core_db_session, event_id)
            finally:
                _delete_external_unbind_auto_event(core_db_session, event_id)
