"""Контрактные тесты истории постановки и снятия с учёта.

Источники контракта: Jira PKAUSN-1667, Confluence 191365915,
OpenAPI admin-backend и ausn-core RegistrationAdminService.
"""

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
class RegistrationProcessData:
    """Идентификаторы изолированных процессов для проверки фильтра."""

    inn: str
    registration_id: int
    unregistration_id: str


@pytest.fixture
def admin_client() -> Iterator[HttpClient]:
    """HTTP-клиент admin-backend."""
    client = HttpClient(base_url=ADMIN_BASE_URL)
    yield client
    client.close()


def _test_inn() -> str:
    """Возвращает уникальный 12-значный ИНН-подобный идентификатор."""
    return f"1667{uuid.uuid4().int % 100_000_000:08d}"


def _execute(
    core_db_session: DatabaseSession,
    query: str,
    params: dict[str, Any] | None = None,
) -> None:
    with core_db_session.session() as session:
        session.execute(text(query), params or {})
        session.commit()


def _cleanup(core_db_session: DatabaseSession, inn: str) -> None:
    """Удаляет только записи выделенного ИНН в порядке внешних ключей."""
    _execute(
        core_db_session,
        """
        DELETE FROM cancel_document WHERE inn = :inn;
        DELETE FROM registration_process WHERE inn = :inn;
        DELETE FROM unregistration_process WHERE inn = :inn;
        DELETE FROM taxpayer_registry WHERE inn = :inn;
        DELETE FROM profiles WHERE inn = :inn;
        """,
        {"inn": inn},
    )


def _insert_profile(core_db_session: DatabaseSession, inn: str) -> None:
    _execute(
        core_db_session,
        """
        INSERT INTO profiles(inn, permission, registration_status, created_date, updated_date)
        VALUES (:inn, 'DEFAULT', 'AUSN_CLIENT', NOW(), NOW())
        """,
        {"inn": inn},
    )


def _seed_processes(core_db_session: DatabaseSession, inn: str) -> RegistrationProcessData:
    """Создаёт по одному процессу регистрации и снятия по product SQL."""
    registration_document_id = f"qa-reg-{uuid.uuid4().hex}"
    unregistration_document_id = str(uuid.uuid4())
    unregistration_data = json.dumps(
        {
            "id": unregistration_document_id,
            "reason": "TEST",
            "usnRegister": "0",
            "eshnRegister": "0",
        }
    )

    with core_db_session.session() as session:
        session.execute(
            text(
                """
                INSERT INTO profiles(inn, permission, registration_status, created_date, updated_date)
                VALUES (:inn, 'DEFAULT', 'AUSN_CLIENT', NOW(), NOW())
                """
            ),
            {"inn": inn},
        )
        registration_id = session.execute(
            text(
                """
                INSERT INTO registration_process(
                    inn,
                    document_id,
                    registration_request_date,
                    tax_object,
                    status,
                    stage,
                    created_date,
                    updated_date
                )
                VALUES (
                    :inn,
                    :document_id,
                    '2026-07-16T09:00:00Z',
                    'INCOME',
                    'COMPLETED',
                    'TAXPAYER_STATUS_RECEIVED',
                    '2026-07-16 09:00:00+00',
                    '2026-07-16 09:00:00+00'
                )
                RETURNING id
                """
            ),
            {"inn": inn, "document_id": registration_document_id},
        ).scalar_one()
        session.execute(
            text(
                """
                INSERT INTO unregistration_process(
                    inn,
                    document_id,
                    data,
                    status,
                    stage,
                    created_date,
                    updated_date
                )
                VALUES (
                    :inn,
                    :document_id,
                    CAST(:data AS jsonb),
                    'PROCESSING',
                    'UNREGISTRATION_ID_REQUESTED',
                    '2026-07-16 10:00:00+00',
                    '2026-07-16 10:00:00+00'
                )
                """
            ),
            {
                "inn": inn,
                "document_id": unregistration_document_id,
                "data": unregistration_data,
            },
        )
        session.commit()

    return RegistrationProcessData(
        inn=inn,
        registration_id=int(registration_id),
        unregistration_id=unregistration_document_id,
    )


@pytest.fixture
def empty_profile(core_db_session: DatabaseSession) -> Iterator[str]:
    """Создаёт профиль без процессов и гарантированно удаляет его."""
    inn = _test_inn()
    _cleanup(core_db_session, inn)
    _insert_profile(core_db_session, inn)
    try:
        yield inn
    finally:
        _cleanup(core_db_session, inn)


@pytest.fixture
def process_data(core_db_session: DatabaseSession) -> Iterator[RegistrationProcessData]:
    """Создаёт процессы для фильтров и гарантированно удаляет их."""
    inn = _test_inn()
    _cleanup(core_db_session, inn)
    data = _seed_processes(core_db_session, inn)
    try:
        yield data
    finally:
        _cleanup(core_db_session, inn)


def _get(
    admin_client: HttpClient,
    headers: dict[str, str],
    inn: str,
    query: str = "",
) -> httpx.Response:
    return admin_client.get(
        f"/api/v1/admin/taxpayers/{inn}/processes/registration{query}",
        headers=headers,
    )


@allure.feature("Панель администратора — процессы налогоплательщика")
@allure.story("GET истории постановки и снятия")
@pytest.mark.admin_api
@pytest.mark.pkausn_1667
class TestAdminRegistrationProcesses:
    """Минимальная регрессия контракта PKAUSN-1667."""

    def test_returns_registration_and_unregistration_sorted_by_updated_at(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        process_data: RegistrationProcessData,
    ) -> None:
        response = _get(admin_client, admin_auth_headers, process_data.inn)

        assert response.status_code == 200, response.text
        body = response.json()
        assert body["inn"] == process_data.inn
        assert [(item["id"], item["processEvent"], item["status"]) for item in body["processes"]] == [
            (process_data.unregistration_id, "UNREGISTRATION", "PROCESSING"),
            (str(process_data.registration_id), "REGISTRATION", "SUCCESS"),
        ]
        updated_at = [item["updatedAt"] for item in body["processes"]]
        assert updated_at == sorted(updated_at, reverse=True)
        assert (body["currentPage"], body["pageSize"], body["totalPages"]) == (0, 20, 1)

    def test_filters_by_success_status(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        process_data: RegistrationProcessData,
    ) -> None:
        response = _get(admin_client, admin_auth_headers, process_data.inn, "?status=SUCCESS")

        assert response.status_code == 200, response.text
        assert [(item["id"], item["status"]) for item in response.json()["processes"]] == [
            (str(process_data.registration_id), "SUCCESS")
        ]

    def test_existing_profile_without_processes_returns_empty_history(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        empty_profile: str,
    ) -> None:
        response = _get(admin_client, admin_auth_headers, empty_profile)

        assert response.status_code == 200, response.text
        body = response.json()
        assert body["processes"] == []
        assert body["totalPages"] == 0

    def test_unknown_taxpayer_returns_404(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        response = _get(admin_client, admin_auth_headers, _test_inn())

        assert response.status_code == 404, response.text
        assert response.text.strip(), "Ответ 404 должен содержать описание ошибки"

    def test_invalid_status_returns_400(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        empty_profile: str,
    ) -> None:
        response = _get(admin_client, admin_auth_headers, empty_profile, "?status=INVALID")

        assert response.status_code == 400, response.text
        error = response.json()
        assert error.get("message") or error.get("code"), error

    def test_without_authorization_returns_401(self, admin_client: HttpClient) -> None:
        response = admin_client.get(f"/api/v1/admin/taxpayers/{_test_inn()}/processes/registration")

        assert response.status_code == 401, response.text
        assert response.text.strip(), "Ответ 401 должен содержать описание ошибки"

    def test_filters_registration_by_numeric_process_id(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        process_data: RegistrationProcessData,
    ) -> None:
        response = _get(
            admin_client,
            admin_auth_headers,
            process_data.inn,
            f"?processId={process_data.registration_id}",
        )

        assert response.status_code == 200, response.text
        assert [item["id"] for item in response.json()["processes"]] == [str(process_data.registration_id)]

    @pytest.mark.pkausn_1886
    def test_filters_unregistration_by_uuid_process_id(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        process_data: RegistrationProcessData,
    ) -> None:
        response = _get(
            admin_client,
            admin_auth_headers,
            process_data.inn,
            f"?processId={process_data.unregistration_id}",
        )

        if response.status_code == 400:
            error = response.json()
            expected_message = f"processId must be a valid Long: {process_data.unregistration_id}"
            assert error.get("message") == expected_message, error
            pytest.xfail("PKAUSN-1886: UUID processId ошибочно преобразуется в Long")

        assert response.status_code == 200, response.text
        assert [item["id"] for item in response.json()["processes"]] == [process_data.unregistration_id]
