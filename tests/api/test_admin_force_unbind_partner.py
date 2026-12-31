"""Contract tests for manual partner unbind through admin-backend."""

import json
import time
import uuid
from collections.abc import Iterator
from datetime import datetime
from typing import Any

import allure
import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from src.clients.api import HttpClient
from src.clients.database import DatabaseSession


ADMIN_BASE_URL = "http://127.0.0.1:8884/ausn-service"
FORCE_UNBIND_PATH = "/api/v1/admin/tooling/force-unbind-partner-request"


@pytest.fixture
def admin_client() -> Iterator[HttpClient]:
    client = HttpClient(base_url=ADMIN_BASE_URL, timeout=10.0)
    yield client
    client.close()


def _unique_inn() -> str:
    """Return an isolated 12-digit INN-like value."""
    return f"9{uuid.uuid4().int % 100_000_000_000:011d}"


def _execute(
    core_db_session: DatabaseSession,
    query: str,
    params: dict[str, Any] | None = None,
) -> None:
    with core_db_session.session() as session:
        session.execute(text(query), params or {})
        session.commit()


def _insert_profile(
    core_db_session: DatabaseSession,
    inn: str,
    *,
    registration_status: str = "AUSN_CLIENT",
    bind_partner_status: str = "BIND",
) -> None:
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
            'DEFAULT',
            :registration_status,
            :bind_partner_status,
            0,
            NOW(),
            NOW(),
            NOW()
        );
        """,
        {
            "inn": inn,
            "registration_status": registration_status,
            "bind_partner_status": bind_partner_status,
        },
    )


def _insert_active_unbind_process(
    core_db_session: DatabaseSession,
    inn: str,
    *,
    status: str = "PROCESSING",
) -> int:
    with core_db_session.session() as session:
        process_id = session.execute(
            text(
                """
                INSERT INTO unbind_partner_process(
                    inn,
                    outer_id,
                    status,
                    request_id,
                    refusal_to_accept,
                    created_date,
                    updated_date
                )
                VALUES (:inn, :outer_id, :status, NULL, NULL, NOW(), NOW())
                RETURNING id;
                """
            ),
            {"inn": inn, "outer_id": str(uuid.uuid4()), "status": status},
        ).scalar_one()
        session.commit()
    return int(process_id)


def _process_ids(core_db_session: DatabaseSession, inn: str | None) -> set[int]:
    with core_db_session.session() as session:
        rows = session.execute(
            text("SELECT id FROM unbind_partner_process WHERE inn = :inn"),
            {"inn": inn},
        )
        return {int(row.id) for row in rows}


def _message_request_ids(core_db_session: DatabaseSession, inn: str | None) -> set[str]:
    with core_db_session.session() as session:
        rows = session.execute(
            text(
                """
                SELECT id
                FROM message_requests
                WHERE params = CAST(:inn_json AS jsonb)
                """
            ),
            {"inn_json": json.dumps(inn)},
        )
        return {str(row.id) for row in rows}


def _unbind_message_request_ids(core_db_session: DatabaseSession, inn: str) -> set[str]:
    with core_db_session.session() as session:
        rows = session.execute(
            text(
                """
                SELECT id
                FROM message_requests
                WHERE type = 'UNBIND_PARTNER_WITH_INN_POST'
                  AND params = CAST(:inn_json AS jsonb)
                """
            ),
            {"inn_json": json.dumps(inn)},
        )
        return {str(row.id) for row in rows}


def _process_status(core_db_session: DatabaseSession, process_id: int) -> str:
    with core_db_session.session() as session:
        status = session.execute(
            text("SELECT status FROM unbind_partner_process WHERE id = :process_id"),
            {"process_id": process_id},
        ).scalar_one()
    return str(status)


def _wait_for_new_process(
    core_db_session: DatabaseSession,
    inn: str,
    existing_ids: set[int],
    timeout: float = 10.0,
) -> set[int]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        new_ids = _process_ids(core_db_session, inn) - existing_ids
        if new_ids:
            return new_ids
        time.sleep(0.25)
    return _process_ids(core_db_session, inn) - existing_ids


def _wait_for_new_message_request(
    core_db_session: DatabaseSession,
    inn: str,
    existing_ids: set[str],
    timeout: float = 10.0,
) -> set[str]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        new_ids = _unbind_message_request_ids(core_db_session, inn) - existing_ids
        if new_ids:
            return new_ids
        time.sleep(0.25)
    return _unbind_message_request_ids(core_db_session, inn) - existing_ids


def _assert_artifact_sets_stable(
    core_db_session: DatabaseSession,
    inn: str,
    existing_process_ids: set[int],
    expected_new_process_ids: set[int],
    existing_message_ids: set[str],
    expected_new_message_ids: set[str],
    stability_window: float = 2.0,
) -> None:
    deadline = time.monotonic() + stability_window
    while time.monotonic() < deadline:
        assert _process_ids(core_db_session, inn) - existing_process_ids == expected_new_process_ids
        assert _unbind_message_request_ids(core_db_session, inn) - existing_message_ids == expected_new_message_ids
        time.sleep(0.25)
    assert _process_ids(core_db_session, inn) - existing_process_ids == expected_new_process_ids
    assert _unbind_message_request_ids(core_db_session, inn) - existing_message_ids == expected_new_message_ids


def _owned_row_counts(core_db_session: DatabaseSession, inn: str) -> tuple[int, int]:
    with core_db_session.session() as session:
        process_count = session.execute(
            text("SELECT COUNT(*) FROM unbind_partner_process WHERE inn = :inn"),
            {"inn": inn},
        ).scalar_one()
        message_count = session.execute(
            text(
                """
                SELECT COUNT(*)
                FROM message_requests
                WHERE params = CAST(:inn_json AS jsonb)
                """
            ),
            {"inn_json": json.dumps(inn)},
        ).scalar_one()
    return int(process_count), int(message_count)


def _cleanup_test_inn(core_db_session: DatabaseSession, inn: str) -> None:
    """Delete exact-INN rows and require a bounded quiescent cleanup window."""
    deadline = time.monotonic() + 10.0
    zero_since: float | None = None
    last_error: SQLAlchemyError | None = None
    while time.monotonic() < deadline:
        try:
            _execute(
                core_db_session,
                """
                DELETE FROM unbind_partner_process WHERE inn = :inn;
                DELETE FROM message_requests
                WHERE params = CAST(:inn_json AS jsonb);
                DELETE FROM auto_unbind_processes WHERE inn = :inn;
                DELETE FROM taxpayers_on_dbo WHERE inn = :inn;
                DELETE FROM profiles WHERE inn = :inn;
                """,
                {"inn": inn, "inn_json": json.dumps(inn)},
            )
            last_error = None
        except SQLAlchemyError as exc:
            last_error = exc

        if _owned_row_counts(core_db_session, inn) == (0, 0):
            zero_since = zero_since or time.monotonic()
            if time.monotonic() - zero_since >= 1.0:
                return
        else:
            zero_since = None
        time.sleep(0.25)

    if last_error is not None:
        raise AssertionError(f"Cleanup failed for owned INN {inn}") from last_error
    assert _owned_row_counts(core_db_session, inn) == (0, 0)
    raise AssertionError(f"Owned rows did not stay absent for INN {inn}")


@pytest.fixture
def bound_profile_inn(core_db_session: DatabaseSession) -> Iterator[str]:
    inn = _unique_inn()
    _insert_profile(core_db_session, inn)
    try:
        yield inn
    finally:
        _cleanup_test_inn(core_db_session, inn)


@pytest.fixture
def profile_with_active_unbind(
    core_db_session: DatabaseSession,
) -> Iterator[tuple[str, int]]:
    inn = _unique_inn()
    _insert_profile(core_db_session, inn)
    process_id = _insert_active_unbind_process(core_db_session, inn)
    try:
        yield inn, process_id
    finally:
        _cleanup_test_inn(core_db_session, inn)


@pytest.fixture
def profile_blocked_by_rule(
    request: pytest.FixtureRequest,
    core_db_session: DatabaseSession,
) -> Iterator[str]:
    rule = str(request.param)
    inn = _unique_inn()
    if rule == "profile-missing":
        pass
    elif rule == "registration-status":
        _insert_profile(core_db_session, inn, registration_status="IS_NOT_AUSN_CLIENT")
    elif rule == "not-bound":
        _insert_profile(core_db_session, inn, bind_partner_status="NOT_BIND")
    else:
        _insert_profile(core_db_session, inn)

    if rule == "active-manual-init":
        _insert_active_unbind_process(core_db_session, inn, status="INIT")
    elif rule == "taxpayer-on-dbo":
        _execute(
            core_db_session,
            """
            INSERT INTO taxpayers_on_dbo(inn, created_date, updated_date)
            VALUES (:inn, NOW(), NOW());
            """,
            {"inn": inn},
        )
    elif rule in {"active-auto-new", "active-auto-processing"}:
        status = "NEW" if rule == "active-auto-new" else "PROCESSING"
        _execute(
            core_db_session,
            """
            INSERT INTO auto_unbind_processes(
                id,
                source_type,
                source_event_id,
                inn,
                reason_code,
                unbind_date,
                status,
                retry_attempts,
                retry_deadline_at,
                created_at,
                updated_at
            )
            VALUES (
                CAST(:process_id AS uuid),
                'EXTERNAL_REQUEST',
                :source_event_id,
                :inn,
                'TAXPAYER_NOT_BOUND',
                NOW(),
                :status,
                0,
                NOW() + INTERVAL '7 days',
                NOW(),
                NOW()
            );
            """,
            {
                "process_id": str(uuid.uuid4()),
                "source_event_id": f"qa-event-{uuid.uuid4().hex}",
                "inn": inn,
                "status": status,
            },
        )
    elif rule == "bind-request-in-progress":
        _execute(
            core_db_session,
            """
            INSERT INTO message_requests(id, created_date, status, updated_date, type, params)
            VALUES (
                :request_id,
                NOW(),
                'IN_PROGRESS',
                NOW(),
                'BIND_PARTNER_WITH_INN_POST',
                CAST(:inn_json AS jsonb)
            );
            """,
            {"request_id": f"qa-bind-{uuid.uuid4().hex}", "inn_json": json.dumps(inn)},
        )

    try:
        yield inn
    finally:
        _cleanup_test_inn(core_db_session, inn)


def _assert_error(response: httpx.Response, expected_status: int) -> dict[str, Any]:
    assert response.status_code == expected_status, response.text
    body = response.json()
    assert isinstance(body, dict), body
    return body


def _assert_action_not_allowed(response: httpx.Response) -> None:
    body = _assert_error(response, 409)
    assert body["error"] == "ACTION_NOT_ALLOWED"
    assert body["message"] == "Отвязка невозможна. Проверьте данные запроса"
    assert isinstance(body.get("timestamp"), str)
    datetime.fromisoformat(body["timestamp"].replace("Z", "+00:00"))


@allure.feature("Admin Panel")
@allure.story("Ручная отвязка партнёра")
@pytest.mark.admin_api
@pytest.mark.rest_api
class TestAdminManualPartnerUnbind:
    def test_valid_request_starts_one_unbind_process(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
        bound_profile_inn: str,
    ) -> None:
        process_ids_before = _process_ids(core_db_session, bound_profile_inn)
        message_ids_before = _unbind_message_request_ids(core_db_session, bound_profile_inn)

        response = admin_client.post(
            FORCE_UNBIND_PATH,
            headers=admin_auth_headers,
            json={"inn": bound_profile_inn},
        )

        assert response.status_code == 200, response.text
        assert response.json() == "OK"
        new_process_ids = _wait_for_new_process(
            core_db_session,
            bound_profile_inn,
            process_ids_before,
        )
        assert len(new_process_ids) == 1
        new_message_ids = _wait_for_new_message_request(
            core_db_session,
            bound_profile_inn,
            message_ids_before,
        )
        assert len(new_message_ids) == 1
        new_process_id = next(iter(new_process_ids))
        assert _process_status(core_db_session, new_process_id) == "PROCESSING"
        _assert_artifact_sets_stable(
            core_db_session,
            bound_profile_inn,
            process_ids_before,
            new_process_ids,
            message_ids_before,
            new_message_ids,
        )

    @pytest.mark.parametrize(
        "payload",
        [
            pytest.param({}, id="missing-inn"),
            pytest.param({"inn": None}, id="null-inn"),
            pytest.param({"inn": ""}, id="empty-inn"),
            pytest.param({"inn": "invalid"}, id="non-numeric-inn"),
            pytest.param({"inn": "1" * 13}, id="too-long-inn"),
        ],
    )
    def test_invalid_inn_returns_400_without_starting_process(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
        payload: dict[str, Any],
    ) -> None:
        inn = payload.get("inn", "")
        process_ids_before = _process_ids(core_db_session, inn)

        response = admin_client.post(
            FORCE_UNBIND_PATH,
            headers=admin_auth_headers,
            json=payload,
        )

        _assert_error(response, 400)
        assert _process_ids(core_db_session, inn) == process_ids_before

    def test_request_without_authorization_returns_401(
        self,
        admin_client: HttpClient,
    ) -> None:
        response = admin_client.post(FORCE_UNBIND_PATH, json={"inn": _unique_inn()})

        assert response.status_code == 401, response.text

    def test_active_process_returns_conflict_without_duplicate(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
        profile_with_active_unbind: tuple[str, int],
    ) -> None:
        inn, active_process_id = profile_with_active_unbind

        response = admin_client.post(
            FORCE_UNBIND_PATH,
            headers=admin_auth_headers,
            json={"inn": inn},
        )

        _assert_action_not_allowed(response)
        assert _process_ids(core_db_session, inn) == {active_process_id}

    @pytest.mark.parametrize(
        "profile_blocked_by_rule",
        [
            pytest.param("profile-missing", id="profile-missing"),
            pytest.param("registration-status", id="registration-status"),
            pytest.param("not-bound", id="not-bound"),
            pytest.param("taxpayer-on-dbo", id="taxpayer-on-dbo"),
            pytest.param("active-manual-init", id="active-manual-init"),
            pytest.param("active-auto-new", id="active-auto-new"),
            pytest.param("active-auto-processing", id="active-auto-processing"),
            pytest.param("bind-request-in-progress", id="bind-request-in-progress"),
        ],
        indirect=True,
    )
    def test_business_rule_conflict_does_not_create_unbind_artifacts(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
        profile_blocked_by_rule: str,
    ) -> None:
        inn = profile_blocked_by_rule
        process_ids_before = _process_ids(core_db_session, inn)
        message_ids_before = _message_request_ids(core_db_session, inn)

        response = admin_client.post(
            FORCE_UNBIND_PATH,
            headers=admin_auth_headers,
            json={"inn": inn},
        )

        _assert_action_not_allowed(response)
        assert _process_ids(core_db_session, inn) == process_ids_before
        assert _message_request_ids(core_db_session, inn) == message_ids_before
