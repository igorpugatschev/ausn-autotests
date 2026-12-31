"""Regression tests for PKAUSN-1672 Admin Panel bind-process history."""

import json
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

import allure
import httpx
import pytest
from sqlalchemy import text

from src.clients.api import HttpClient
from src.clients.database import DatabaseSession


ADMIN_BASE_URL = "http://127.0.0.1:8884/ausn-service"


@dataclass(frozen=True)
class BindProcessData:
    """Identifiers of all bind-history records owned by one test."""

    inn: str
    bind_id: str
    manual_unbind_id: str
    auto_unbind_id: str


@pytest.fixture
def admin_client() -> Iterator[HttpClient]:
    """Create an HTTP client for admin-backend."""
    client = HttpClient(base_url=ADMIN_BASE_URL)
    yield client
    client.close()


def _test_inn() -> str:
    """Return an isolated 12-digit INN-like value for PKAUSN-1672."""
    return f"1672{uuid.uuid4().int % 100_000_000:08d}"


def _execute(
    core_db_session: DatabaseSession,
    query: str,
    params: dict[str, Any] | None = None,
) -> None:
    with core_db_session.session() as session:
        session.execute(text(query), params or {})
        session.commit()


def _insert_manual_unbind(core_db_session: DatabaseSession, inn: str, outer_id: str) -> str:
    with core_db_session.session() as session:
        process_id = session.execute(
            text(
                """
                INSERT INTO unbind_partner_process(
                    inn,
                    outer_id,
                    status,
                    refusal_to_accept,
                    created_date,
                    updated_date
                )
                VALUES (
                    :inn,
                    :outer_id,
                    'ERROR',
                    '[{"reasonCode": "QA_ERROR", "reasonDescription": "Manual unbind failed"}]'::jsonb,
                    NOW() - INTERVAL '2 days',
                    NOW() - INTERVAL '2 days'
                )
                RETURNING id;
                """
            ),
            {"inn": inn, "outer_id": outer_id},
        ).scalar_one()
        session.commit()
    return str(process_id)


def _insert_profile(core_db_session: DatabaseSession, inn: str) -> None:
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
            'AUSN_CLIENT',
            'NOT_BIND',
            0,
            NOW(),
            NOW(),
            NOW()
        );
        """,
        {"inn": inn},
    )


def _cleanup(
    core_db_session: DatabaseSession,
    inn: str,
    *,
    message_request_id: str | None = None,
) -> None:
    """Delete only records owned by the current test INN."""
    _execute(
        core_db_session,
        """
        DELETE FROM auto_unbind_processes WHERE inn = :inn;
        DELETE FROM unbind_partner_process WHERE inn = :inn;
        DELETE FROM message_requests
        WHERE id = :message_request_id
          AND type = 'BIND_PARTNER_WITH_INN_POST'
          AND params = CAST(:inn_json AS jsonb);
        DELETE FROM taxpayers_on_dbo WHERE inn = :inn;
        DELETE FROM profiles WHERE inn = :inn;
        """,
        {
            "inn": inn,
            "inn_json": json.dumps(inn),
            "message_request_id": message_request_id,
        },
    )


def _assert_error_response(response: httpx.Response, expected_status: int) -> None:
    """Validate both HTTP status and a non-empty error representation."""
    assert response.status_code == expected_status, response.text
    assert response.text.strip(), "Error response body must not be empty"
    if "application/json" in response.headers.get("content-type", ""):
        body = response.json()
        assert isinstance(body, dict), "Error response must be a JSON object"
        assert body, "Error response JSON object must not be empty"
        assert any(key in body for key in ("message", "error", "detail", "errors", "status")), body


@pytest.fixture
def existing_profile_inn(core_db_session: DatabaseSession) -> Iterator[str]:
    inn = _test_inn()
    _insert_profile(core_db_session, inn)
    try:
        yield inn
    finally:
        _cleanup(core_db_session, inn)


@pytest.fixture
def bind_process_data(core_db_session: DatabaseSession) -> Iterator[BindProcessData]:
    inn = _test_inn()
    bind_id = f"qa-1672-bind-{uuid.uuid4().hex}"
    manual_outer_id = f"qa-1672-manual-{uuid.uuid4().hex}"
    auto_unbind_id = str(uuid.uuid4())
    _insert_profile(core_db_session, inn)
    try:
        _execute(
            core_db_session,
            """
            INSERT INTO message_requests(id, created_date, status, updated_date, type, params)
            VALUES (
                :bind_id,
                NOW() - INTERVAL '3 days',
                'SUCCESS',
                NOW() - INTERVAL '3 days',
                'BIND_PARTNER_WITH_INN_POST',
                CAST(:inn_json AS jsonb)
            );
            """,
            {
                "bind_id": bind_id,
                "inn_json": json.dumps(inn),
            },
        )
        manual_unbind_id = _insert_manual_unbind(core_db_session, inn, manual_outer_id)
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
                last_failure_reason,
                created_at,
                updated_at
            )
            VALUES (
                CAST(:auto_unbind_id AS uuid),
                'EXTERNAL_REQUEST',
                :source_event_id,
                :inn,
                'TAXPAYER_NOT_BOUND',
                NOW() - INTERVAL '1 day',
                'FAILED',
                1,
                NOW() + INTERVAL '7 days',
                'Auto unbind failed',
                NOW() - INTERVAL '1 day',
                NOW() - INTERVAL '1 day'
            );
            """,
            {
                "auto_unbind_id": auto_unbind_id,
                "source_event_id": f"qa-1672-event-{uuid.uuid4().hex}",
                "inn": inn,
            },
        )
        yield BindProcessData(
            inn=inn,
            bind_id=bind_id,
            manual_unbind_id=manual_unbind_id,
            auto_unbind_id=auto_unbind_id,
        )
    finally:
        _cleanup(core_db_session, inn, message_request_id=bind_id)


@allure.feature("Admin Panel - Bind Processes")
@allure.story("GET /taxpayers/{inn}/processes/binds")
@pytest.mark.admin_api
@pytest.mark.pkausn_1672
class TestAdminBindProcesses:
    """Minimal regression coverage for PKAUSN-1672."""

    def test_existing_profile_without_processes_returns_empty_page(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        existing_profile_inn: str,
    ) -> None:
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{existing_profile_inn}/processes/binds",
            headers=admin_auth_headers,
        )

        assert response.status_code == 200, response.text
        body = response.json()
        assert body["inn"] == existing_profile_inn
        assert body["process"] == []
        assert body["currentPage"] == 0
        assert body["totalPages"] == 0

    def test_unknown_profile_returns_404(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        inn = _test_inn()

        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{inn}/processes/binds",
            headers=admin_auth_headers,
        )

        _assert_error_response(response, 404)

    def test_invalid_status_returns_400(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        existing_profile_inn: str,
    ) -> None:
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{existing_profile_inn}/processes/binds?status=INVALID",
            headers=admin_auth_headers,
        )

        _assert_error_response(response, 400)

    def test_invalid_page_size_returns_400(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        existing_profile_inn: str,
    ) -> None:
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{existing_profile_inn}/processes/binds?pageSize=0",
            headers=admin_auth_headers,
        )

        _assert_error_response(response, 400)

    def test_request_without_authorization_returns_401(
        self,
        admin_client: HttpClient,
    ) -> None:
        response = admin_client.get(f"/api/v1/admin/taxpayers/{_test_inn()}/processes/binds")

        _assert_error_response(response, 401)

    def test_bind_process_can_be_filtered_by_process_id(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        bind_process_data: BindProcessData,
    ) -> None:
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{bind_process_data.inn}/processes/binds?processId={bind_process_data.bind_id}",
            headers=admin_auth_headers,
        )

        assert response.status_code == 200, response.text
        body = response.json()
        assert len(body["process"]) == 1
        process = body["process"][0]
        assert process["id"] == bind_process_data.bind_id
        assert process["updatedAt"]
        assert process["processEvent"] == "BIND"
        assert process["status"] == "SUCCESS"
        if "refusalToAccept" in process:
            assert process["refusalToAccept"] is None

    def test_process_history_aggregates_events_with_mapped_statuses_in_descending_order(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        bind_process_data: BindProcessData,
    ) -> None:
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{bind_process_data.inn}/processes/binds",
            headers=admin_auth_headers,
        )

        assert response.status_code == 200, response.text
        processes = response.json()["process"]
        assert [process["id"] for process in processes] == [
            bind_process_data.auto_unbind_id,
            bind_process_data.manual_unbind_id,
            bind_process_data.bind_id,
        ]
        assert [(process["processEvent"], process["status"]) for process in processes] == [
            ("AUTO_UNBIND", "ERROR"),
            ("MANUAL_UNBIND", "ERROR"),
            ("BIND", "SUCCESS"),
        ]
        updated_at = [process["updatedAt"] for process in processes]
        assert updated_at == sorted(updated_at, reverse=True)

    def test_success_status_filter_returns_only_successful_bind_process(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        bind_process_data: BindProcessData,
    ) -> None:
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{bind_process_data.inn}/processes/binds?status=SUCCESS",
            headers=admin_auth_headers,
        )

        assert response.status_code == 200, response.text
        processes = response.json()["process"]
        assert [process["id"] for process in processes] == [bind_process_data.bind_id]
        assert processes[0]["status"] == "SUCCESS"

    def test_page_size_limits_processes_and_returns_pagination_metadata(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        bind_process_data: BindProcessData,
    ) -> None:
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{bind_process_data.inn}/processes/binds?page=0&pageSize=2",
            headers=admin_auth_headers,
        )

        assert response.status_code == 200, response.text
        body = response.json()
        assert [process["id"] for process in body["process"]] == [
            bind_process_data.auto_unbind_id,
            bind_process_data.manual_unbind_id,
        ]
        assert body["currentPage"] == 0
        assert body["pageSize"] == 2
        assert body["totalPages"] == 2
