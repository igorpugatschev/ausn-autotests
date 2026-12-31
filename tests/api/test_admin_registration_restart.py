"""Контрактные тесты перезапуска процесса постановки на учёт из админ-панели."""

from __future__ import annotations

import json
import time
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

import allure
import pytest
from sqlalchemy import text

from src.clients.api import HttpClient
from src.clients.database import DatabaseSession


ADMIN_BASE_URL = "http://127.0.0.1:8884/ausn-service"
RESTART_PATH = "/api/v1/admin/taxpayers/{inn}/processes/registration/restart"
INITIAL_STATUS = "PROCESSING"
INITIAL_STAGE = "REGISTRATION_ID_REQUESTED"
REGISTRATION_POST = "REGISTRATION_POST"
SOURCE_REGISTRATION_EXPECTED_DATE = "2026-07-01"


@dataclass(frozen=True)
class RegistrationRestartCase:
    """Исходное состояние одной изолированной проверки перезапуска."""

    source_status: str = "ERROR"
    request_value: dict[str, Any] | None = None
    request_state: str = "valid"
    profile_exists: bool = True
    has_cancel_document: bool = False


@dataclass(frozen=True)
class RegistrationRestartData:
    """Идентификаторы и неизменяемый снимок исходного процесса."""

    inn: str
    source_process_id: int
    source_document_id: str
    source_snapshot: dict[str, Any]


@dataclass(frozen=True)
class RestartArtifactsSnapshot:
    """Полный снимок принадлежащих сценарию артефактов до вызова endpoint."""

    processes: tuple[dict[str, Any], ...]
    histories: tuple[dict[str, Any], ...]
    messages: tuple[dict[str, Any], ...]


def _unique_inn() -> str:
    """Возвращает уникальный 12-значный ИНН, безопасный для параллельных прогонов."""
    return f"9{uuid.uuid4().int % 100_000_000_000:011d}"


def _execute(
    core_db_session: DatabaseSession,
    query: str,
    params: dict[str, Any] | None = None,
) -> None:
    with core_db_session.session() as session:
        session.execute(text(query), params or {})
        session.commit()


def _insert_profile(core_db_session: DatabaseSession, inn: str) -> None:
    _execute(
        core_db_session,
        """
        INSERT INTO profiles (inn, permission, registration_status, created_date, updated_date)
        VALUES (:inn, 'DEFAULT', 'IS_NOT_AUSN_CLIENT', NOW(), NOW())
        """,
        {"inn": inn},
    )


def _insert_registration_process(
    core_db_session: DatabaseSession,
    *,
    inn: str,
    document_id: str,
    status: str,
    registration_expected_date: str,
    request_json: str | None,
) -> int:
    with core_db_session.session() as session:
        process_id = session.execute(
            text(
                """
                INSERT INTO registration_process (
                    inn,
                    document_id,
                    registration_expected_date,
                    tax_object,
                    registration_request_date,
                    status,
                    stage,
                    request,
                    created_date,
                    updated_date
                )
                VALUES (
                    :inn,
                    :document_id,
                    CAST(:registration_expected_date AS date),
                    'INCOME',
                    CAST(:registration_request_date AS timestamptz),
                    :status,
                    :stage,
                    CAST(:request_json AS jsonb),
                    NOW(),
                    NOW()
                )
                RETURNING id
                """,
            ),
            {
                "inn": inn,
                "document_id": document_id,
                "registration_expected_date": registration_expected_date,
                "registration_request_date": "2026-06-01T09:00:00Z",
                "status": status,
                "stage": INITIAL_STAGE,
                "request_json": request_json,
            },
        ).scalar_one()
        session.commit()
    return int(process_id)


def _insert_registration_cancel_document(
    core_db_session: DatabaseSession,
    *,
    inn: str,
    document_id: str,
) -> None:
    _execute(
        core_db_session,
        """
        INSERT INTO cancel_document (
            id,
            inn,
            cancel_request_date,
            document_id,
            type,
            status,
            stage,
            created_date,
            updated_date
        )
        VALUES (
            :cancel_id,
            :inn,
            NOW(),
            :document_id,
            'REGISTRATION',
            'FAILED',
            'REGISTRATION_ID_REQUESTED',
            NOW(),
            NOW()
        )
        """,
        {"cancel_id": str(uuid.uuid4()), "inn": inn, "document_id": document_id},
    )


def _registration_processes(core_db_session: DatabaseSession, inn: str) -> tuple[dict[str, Any], ...]:
    with core_db_session.session() as session:
        rows = session.execute(
            text("SELECT * FROM registration_process WHERE inn = :inn ORDER BY id"),
            {"inn": inn},
        ).mappings()
        return tuple(dict(row) for row in rows)


def _process_histories(core_db_session: DatabaseSession, inn: str) -> tuple[dict[str, Any], ...]:
    with core_db_session.session() as session:
        rows = session.execute(
            text(
                """
                SELECT *
                FROM process_history
                WHERE inn = :inn AND process_type = 'REGISTRATION'
                ORDER BY id
                """,
            ),
            {"inn": inn},
        ).mappings()
        return tuple(dict(row) for row in rows)


def _registration_post_messages(
    core_db_session: DatabaseSession,
    document_ids: set[str],
) -> tuple[dict[str, Any], ...]:
    messages: list[dict[str, Any]] = []
    with core_db_session.session() as session:
        for document_id in sorted(document_ids):
            rows = session.execute(
                text(
                    """
                    SELECT *
                    FROM message_requests
                    WHERE type = :type
                      AND params = CAST(:document_id_json AS jsonb)
                    ORDER BY id
                    """,
                ),
                {"type": REGISTRATION_POST, "document_id_json": json.dumps(document_id)},
            ).mappings()
            messages.extend(dict(row) for row in rows)
    return tuple(messages)


def _artifacts_snapshot(
    core_db_session: DatabaseSession,
    inn: str,
) -> RestartArtifactsSnapshot:
    processes = _registration_processes(core_db_session, inn)
    document_ids = {str(process["document_id"]) for process in processes}
    return RestartArtifactsSnapshot(
        processes=processes,
        histories=_process_histories(core_db_session, inn),
        messages=_registration_post_messages(core_db_session, document_ids),
    )


def _cleanup_registration_restart_data(core_db_session: DatabaseSession, inn: str) -> None:
    """Удаляет только записи текущей fixture в обязательном порядке очистки."""
    process_rows = _registration_processes(core_db_session, inn)
    document_ids = {str(row["document_id"]) for row in process_rows}
    for document_id in document_ids:
        _execute(
            core_db_session,
            """
            DELETE FROM message_requests
            WHERE params = CAST(:document_id_json AS jsonb)
            """,
            {"document_id_json": json.dumps(document_id)},
        )
    _execute(
        core_db_session,
        "DELETE FROM process_history WHERE inn = :inn AND process_type = 'REGISTRATION'",
        {"inn": inn},
    )
    _execute(core_db_session, "DELETE FROM cancel_document WHERE inn = :inn", {"inn": inn})
    _execute(core_db_session, "DELETE FROM registration_process WHERE inn = :inn", {"inn": inn})
    _execute(core_db_session, "DELETE FROM profiles WHERE inn = :inn", {"inn": inn})


@pytest.fixture
def admin_client() -> Iterator[HttpClient]:
    client = HttpClient(base_url=ADMIN_BASE_URL, timeout=10.0)
    yield client
    client.close()


@pytest.fixture
def registration_restart_case(
    request: pytest.FixtureRequest,
    core_db_session: DatabaseSession,
) -> Iterator[RegistrationRestartData]:
    """Создаёт сценарий и включает cleanup до первого INSERT на случай частичного setup."""
    case = request.param if hasattr(request, "param") else RegistrationRestartCase()
    if not isinstance(case, RegistrationRestartCase):
        raise TypeError("registration_restart_case must receive RegistrationRestartCase")

    inn = _unique_inn()
    source_document_id = str(uuid.uuid4())
    if case.request_state == "valid":
        source_request = case.request_value or {
            "id": source_document_id,
            "inn": inn,
            "registrationRequestDate": "2026-06-01T10:00:00+03:00",
            "taxObject": "INCOME",
            "expectedRegisterDate": 2026,
        }
        request_json = json.dumps(
            {
                **source_request,
                "id": source_document_id,
                "inn": inn,
                "registrationExpectedDate": SOURCE_REGISTRATION_EXPECTED_DATE,
            },
        )
    elif case.request_state == "sql-null":
        request_json = None
    elif case.request_state == "jsonb-null":
        request_json = json.dumps(None)
    else:
        raise ValueError(f"Неизвестное состояние request: {case.request_state}")

    try:
        if case.profile_exists:
            _insert_profile(core_db_session, inn)
        source_process_id = _insert_registration_process(
            core_db_session,
            inn=inn,
            document_id=source_document_id,
            status=case.source_status,
            registration_expected_date=SOURCE_REGISTRATION_EXPECTED_DATE,
            request_json=request_json,
        )
        if case.has_cancel_document:
            _insert_registration_cancel_document(
                core_db_session,
                inn=inn,
                document_id=source_document_id,
            )
        source_snapshot = next(
            row for row in _registration_processes(core_db_session, inn) if row["id"] == source_process_id
        )
        yield RegistrationRestartData(
            inn=inn,
            source_process_id=source_process_id,
            source_document_id=source_document_id,
            source_snapshot=source_snapshot,
        )
    finally:
        _cleanup_registration_restart_data(core_db_session, inn)


def _wait_for_restart_artifacts(
    core_db_session: DatabaseSession,
    data: RegistrationRestartData,
    *,
    timeout: float = 10.0,
) -> tuple[dict[str, Any], tuple[dict[str, Any], ...], tuple[dict[str, Any], ...]]:
    deadline = time.monotonic() + timeout
    latest_processes: tuple[dict[str, Any], ...] = ()
    latest_histories: tuple[dict[str, Any], ...] = ()
    latest_messages: tuple[dict[str, Any], ...] = ()
    while time.monotonic() < deadline:
        processes = _registration_processes(core_db_session, data.inn)
        new_processes = tuple(row for row in processes if row["id"] != data.source_process_id)
        document_ids = {str(row["document_id"]) for row in new_processes}
        histories = _process_histories(core_db_session, data.inn)
        messages = _registration_post_messages(core_db_session, document_ids)
        if len(new_processes) == 1 and len(messages) == 1:
            process = new_processes[0]
            expected_history_exists = any(
                history["entity_id"] == str(process["id"])
                and history["source_table"] == "registration_process"
                and history["current_status"] == INITIAL_STATUS
                for history in histories
            )
            if process["status"] == INITIAL_STATUS and process["stage"] == INITIAL_STAGE and expected_history_exists:
                return process, histories, messages
        latest_processes, latest_histories, latest_messages = new_processes, histories, messages
        time.sleep(0.25)
    assert len(latest_processes) == 1, latest_processes
    process = latest_processes[0]
    assert process["status"] == INITIAL_STATUS, process
    assert process["stage"] == INITIAL_STAGE, process
    assert len(latest_messages) == 1, latest_messages
    raise AssertionError(f"Не появилась начальная запись process_history: {latest_histories}")


def _assert_action_not_allowed(response_text: str, status_code: int) -> None:
    assert status_code == 409, response_text
    body = json.loads(response_text)
    assert body["error"] == "ACTION_NOT_ALLOWED"


@allure.feature("Администрирование регистрации")
@allure.story("Перезапуск процесса постановки на учёт")
@pytest.mark.admin_api
@pytest.mark.rest_api
class TestAdminRegistrationRestart:
    @pytest.mark.parametrize(
        "registration_restart_case",
        [
            pytest.param(
                RegistrationRestartCase(
                    source_status="ERROR",
                    request_value={
                        "registrationRequestDate": "2026-06-01T10:00:00+03:00",
                        "taxObject": "INCOME",
                        "expectedRegisterDate": 2026,
                    },
                ),
                id="error",
            ),
            pytest.param(
                RegistrationRestartCase(
                    source_status="INTERNAL_ERROR",
                    request_value={
                        "registrationRequestDate": "2026-06-01T10:00:00+03:00",
                        "taxObject": "INCOME",
                        "expectedRegisterDate": 2026,
                    },
                ),
                id="internal-error",
            ),
        ],
        indirect=True,
    )
    def test_restart_from_failed_process_creates_one_initial_process(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
        registration_restart_case: RegistrationRestartData,
    ) -> None:
        data = registration_restart_case
        response = admin_client.post(RESTART_PATH.format(inn=data.inn), headers=admin_auth_headers)

        assert response.status_code == 200, response.text
        new_process, histories, messages = _wait_for_restart_artifacts(core_db_session, data)
        source_after = next(
            row for row in _registration_processes(core_db_session, data.inn) if row["id"] == data.source_process_id
        )
        assert source_after == data.source_snapshot
        assert len(_registration_processes(core_db_session, data.inn)) == 2
        new_document_id = str(new_process["document_id"])
        assert str(uuid.UUID(new_document_id)) == new_document_id
        assert new_document_id != data.source_document_id
        assert new_process["status"] == INITIAL_STATUS
        assert new_process["stage"] == INITIAL_STAGE
        assert new_process["tax_object"] == data.source_snapshot["tax_object"]
        assert data.source_snapshot["registration_expected_date"] is not None
        assert new_process["registration_expected_date"] == data.source_snapshot["registration_expected_date"]
        source_request = data.source_snapshot["request"]
        assert isinstance(source_request, dict)
        expected_request = {**source_request, "id": new_document_id}
        assert new_process["request"] == expected_request
        assert any(
            history["entity_id"] == str(new_process["id"])
            and history["inn"] == data.inn
            and history["process_type"] == "REGISTRATION"
            and history["source_table"] == "registration_process"
            and history["current_status"] == INITIAL_STATUS
            for history in histories
        )
        assert len(messages) == 1
        assert messages[0]["type"] == REGISTRATION_POST
        assert messages[0]["params"] == new_document_id

    @pytest.mark.parametrize(
        "registration_restart_case",
        [pytest.param(RegistrationRestartCase(source_status="PROCESSING"), id="processing")],
        indirect=True,
    )
    def test_active_process_is_rejected_without_side_effects(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
        registration_restart_case: RegistrationRestartData,
    ) -> None:
        before = _artifacts_snapshot(core_db_session, registration_restart_case.inn)
        response = admin_client.post(
            RESTART_PATH.format(inn=registration_restart_case.inn),
            headers=admin_auth_headers,
        )

        _assert_action_not_allowed(response.text, response.status_code)
        assert _artifacts_snapshot(core_db_session, registration_restart_case.inn) == before

    @pytest.mark.parametrize(
        "registration_restart_case",
        [
            pytest.param(RegistrationRestartCase(source_status="COMPLETED"), id="completed"),
            pytest.param(RegistrationRestartCase(source_status="REJECT"), id="reject"),
        ],
        indirect=True,
    )
    def test_terminal_process_is_rejected_without_side_effects(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
        registration_restart_case: RegistrationRestartData,
    ) -> None:
        before = _artifacts_snapshot(core_db_session, registration_restart_case.inn)
        response = admin_client.post(
            RESTART_PATH.format(inn=registration_restart_case.inn),
            headers=admin_auth_headers,
        )

        _assert_action_not_allowed(response.text, response.status_code)
        assert _artifacts_snapshot(core_db_session, registration_restart_case.inn) == before

    @pytest.mark.parametrize(
        "registration_restart_case",
        [pytest.param(RegistrationRestartCase(has_cancel_document=True), id="registration-cancel")],
        indirect=True,
    )
    def test_registration_cancel_document_blocks_restart_without_side_effects(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
        registration_restart_case: RegistrationRestartData,
    ) -> None:
        before = _artifacts_snapshot(core_db_session, registration_restart_case.inn)
        response = admin_client.post(
            RESTART_PATH.format(inn=registration_restart_case.inn),
            headers=admin_auth_headers,
        )

        _assert_action_not_allowed(response.text, response.status_code)
        assert _artifacts_snapshot(core_db_session, registration_restart_case.inn) == before

    @pytest.mark.parametrize(
        "registration_restart_case",
        [
            pytest.param(RegistrationRestartCase(request_state="sql-null"), id="sql-null"),
            pytest.param(RegistrationRestartCase(request_state="jsonb-null"), id="jsonb-null"),
        ],
        indirect=True,
    )
    def test_missing_stored_request_is_rejected_without_side_effects(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
        registration_restart_case: RegistrationRestartData,
    ) -> None:
        before = _artifacts_snapshot(core_db_session, registration_restart_case.inn)
        response = admin_client.post(
            RESTART_PATH.format(inn=registration_restart_case.inn),
            headers=admin_auth_headers,
        )

        _assert_action_not_allowed(response.text, response.status_code)
        assert _artifacts_snapshot(core_db_session, registration_restart_case.inn) == before

    @pytest.mark.parametrize(
        "registration_restart_case",
        [pytest.param(RegistrationRestartCase(profile_exists=False), id="profile-absent")],
        indirect=True,
    )
    def test_process_without_profile_returns_not_found_without_side_effects(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
        registration_restart_case: RegistrationRestartData,
    ) -> None:
        before = _artifacts_snapshot(core_db_session, registration_restart_case.inn)
        response = admin_client.post(
            RESTART_PATH.format(inn=registration_restart_case.inn),
            headers=admin_auth_headers,
        )

        assert response.status_code == 404, response.text
        assert _artifacts_snapshot(core_db_session, registration_restart_case.inn) == before

    def test_request_without_authorization_returns_unauthorized(self, admin_client: HttpClient) -> None:
        response = admin_client.post(RESTART_PATH.format(inn=_unique_inn()))

        assert response.status_code == 401, response.text
