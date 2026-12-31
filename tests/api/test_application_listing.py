"""Контрактные тесты списка заявлений налогоплательщика."""

import json
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC
from datetime import datetime
from typing import Any

import allure
import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from src.clients.api import HttpClient
from src.clients.database import DatabaseSession


APPLICATION_URL = "/api/v1/application"
DATE_WINDOW = {"dateFrom": "2099-01-01", "dateTo": "2099-01-06"}

pytestmark = [pytest.mark.application_listing, pytest.mark.rest_api]


@dataclass(frozen=True)
class OwnedApplicationIds:
    """UUID управляемых тестом заявлений в ожидаемом порядке."""

    possibility_newer: str
    possibility_older: str
    registration_newer: str
    registration_older: str
    other_taxpayer: str

    @property
    def all_for_current_taxpayer(self) -> list[str]:
        return [
            self.possibility_newer,
            self.registration_newer,
            self.registration_older,
            self.possibility_older,
        ]

    def for_type(self, application_type: str) -> list[str]:
        if application_type == "POSSIBILITY_TAXPAYER":
            return [self.possibility_newer, self.possibility_older]
        if application_type == "REGISTRATION_APPLICATION":
            return [self.registration_newer, self.registration_older]
        raise AssertionError(f"Неподдерживаемый тип в тесте: {application_type}")


def _auth_headers(token: str) -> dict[str, str]:
    return {
        "Accept": "application/json",
        "Authorization": token,
        "X-Client-Data": token,
    }


def _assert_page_envelope(
    body: dict[str, Any],
    *,
    expected_ids: list[str],
    current_page: int,
    page_size: int,
    total_items: int,
    total_pages: int,
) -> None:
    assert isinstance(body.get("content"), list)
    assert [item["id"] for item in body["content"]] == expected_ids
    assert body["currentPage"] == current_page
    assert body["pageSize"] == page_size
    assert body["totalItems"] == total_items
    assert body["totalPages"] == total_pages


@pytest.fixture
def authorized_application_inn(
    http_client: HttpClient,
    auth_token_unregistered_ip: str,
    inn_unregistered_ip: str,
) -> str:
    """Проверить, что токен авторизует ожидаемого налогоплательщика."""
    response = http_client.get(
        url="/api/v1/auth",
        headers=_auth_headers(auth_token_unregistered_ip),
    )

    assert response.status_code == 200
    assert response.json()["inn"] == inn_unregistered_ip
    return inn_unregistered_ip


@pytest.fixture
def bind_partner_error_application_id(
    front_db_session: DatabaseSession,
    authorized_application_inn: str,
) -> Iterator[str]:
    """Создать BIND_PARTNER-ошибку и удалить только собственную заявку теста."""
    application_id = str(uuid.uuid4())
    request = {
        "inn": authorized_application_inn,
        "eventSource": "AUTO",
        "periodStartDate": "2026-07-01",
        "createdAt": "2026-07-16T05:00:00Z",
        "fnsMessageId": str(uuid.uuid4()),
        "id": application_id,
    }
    response = {
        "errorMessage": "TAXPAYER_UNREGISTERED: Налогоплательщик не поставлен на учёт",
    }

    with front_db_session.session() as session:
        try:
            taxpayer_id = session.execute(
                text("SELECT id FROM taxpayers WHERE inn = :inn"),
                {"inn": authorized_application_inn},
            ).scalar_one()
            session.execute(
                text(
                    """
                    INSERT INTO applications (
                        id,
                        inn,
                        request_status,
                        application_type,
                        request,
                        response,
                        taxpayer_id,
                        created_at,
                        updated_at
                    )
                    VALUES (
                        CAST(:application_id AS uuid),
                        :inn,
                        'ERROR',
                        'BIND_PARTNER',
                        CAST(:request AS jsonb),
                        CAST(:response AS jsonb),
                        CAST(:taxpayer_id AS uuid),
                        :created_at,
                        :created_at
                    )
                    """,
                ),
                {
                    "application_id": application_id,
                    "inn": authorized_application_inn,
                    "request": json.dumps(request),
                    "response": json.dumps(response),
                    "taxpayer_id": str(taxpayer_id),
                    "created_at": datetime.now(UTC),
                },
            )
            session.commit()

            yield application_id
        finally:
            session.rollback()
            session.execute(
                text(
                    """
                    DELETE FROM application_history
                    WHERE application_id = CAST(:application_id AS uuid)
                    """,
                ),
                {"application_id": application_id},
            )
            session.execute(
                text(
                    """
                    DELETE FROM applications
                    WHERE id = CAST(:application_id AS uuid)
                    """,
                ),
                {"application_id": application_id},
            )
            session.commit()


@pytest.fixture
def owned_application_rows(
    front_db_session: DatabaseSession,
    authorized_application_inn: str,
) -> Iterator[OwnedApplicationIds]:
    """Создать и гарантированно удалить детерминированные заявления."""
    application_ids = OwnedApplicationIds(
        possibility_newer=str(uuid.uuid4()),
        possibility_older=str(uuid.uuid4()),
        registration_newer=str(uuid.uuid4()),
        registration_older=str(uuid.uuid4()),
        other_taxpayer=str(uuid.uuid4()),
    )
    lock_acquired = False
    lock_backend_pid: int | None = None

    with front_db_session.engine.connect() as connection, Session(bind=connection) as session:
        try:
            lock_backend_pid = int(
                session.execute(text("SELECT pg_backend_pid()")).scalar_one(),
            )
            session.execute(
                text("SELECT pg_advisory_lock(hashtext('ausn_qa:application_listing'))"),
            )
            lock_acquired = True

            current_taxpayer = (
                session.execute(
                    text(
                        """
                        SELECT id, inn
                        FROM taxpayers
                        WHERE inn = :inn
                        """,
                    ),
                    {"inn": authorized_application_inn},
                )
                .mappings()
                .one()
            )
            other_taxpayer = (
                session.execute(
                    text(
                        """
                        SELECT id, inn
                        FROM taxpayers
                        WHERE inn <> :inn
                        ORDER BY inn
                        LIMIT 1
                        """,
                    ),
                    {"inn": authorized_application_inn},
                )
                .mappings()
                .one()
            )

            current_taxpayer_id = str(current_taxpayer["id"])
            other_taxpayer_id = str(other_taxpayer["id"])
            rows = [
                {
                    "id": application_ids.possibility_older,
                    "inn": authorized_application_inn,
                    "application_type": "POSSIBILITY_TAXPAYER",
                    "taxpayer_id": current_taxpayer_id,
                    "created_at": datetime(2099, 1, 1, 10, tzinfo=UTC),
                },
                {
                    "id": application_ids.registration_older,
                    "inn": authorized_application_inn,
                    "application_type": "REGISTRATION_APPLICATION",
                    "taxpayer_id": current_taxpayer_id,
                    "created_at": datetime(2099, 1, 2, 10, tzinfo=UTC),
                },
                {
                    "id": application_ids.registration_newer,
                    "inn": authorized_application_inn,
                    "application_type": "REGISTRATION_APPLICATION",
                    "taxpayer_id": current_taxpayer_id,
                    "created_at": datetime(2099, 1, 3, 10, tzinfo=UTC),
                },
                {
                    "id": application_ids.possibility_newer,
                    "inn": authorized_application_inn,
                    "application_type": "POSSIBILITY_TAXPAYER",
                    "taxpayer_id": current_taxpayer_id,
                    "created_at": datetime(2099, 1, 4, 10, tzinfo=UTC),
                },
                {
                    "id": application_ids.other_taxpayer,
                    "inn": str(other_taxpayer["inn"]),
                    "application_type": "POSSIBILITY_TAXPAYER",
                    "taxpayer_id": other_taxpayer_id,
                    "created_at": datetime(2099, 1, 5, 10, tzinfo=UTC),
                },
            ]
            session.execute(
                text(
                    """
                    INSERT INTO applications (
                        id,
                        inn,
                        request_status,
                        application_type,
                        request,
                        response,
                        taxpayer_id,
                        created_at,
                        updated_at
                    )
                    VALUES (
                        CAST(:id AS uuid),
                        :inn,
                        'PROCESSING',
                        :application_type,
                        '{}'::jsonb,
                        '{}'::jsonb,
                        CAST(:taxpayer_id AS uuid),
                        :created_at,
                        :created_at
                    )
                    """,
                ),
                rows,
            )
            session.commit()

            yield application_ids
        finally:
            if lock_acquired:
                session.rollback()
                cleanup_error: BaseException | None = None
                unlock_error: BaseException | None = None
                try:
                    cleanup_params = {
                        "possibility_newer": application_ids.possibility_newer,
                        "possibility_older": application_ids.possibility_older,
                        "registration_newer": application_ids.registration_newer,
                        "registration_older": application_ids.registration_older,
                        "other_taxpayer": application_ids.other_taxpayer,
                    }
                    session.execute(
                        text(
                            """
                            DELETE FROM application_history
                            WHERE application_id IN (
                                CAST(:possibility_newer AS uuid),
                                CAST(:possibility_older AS uuid),
                                CAST(:registration_newer AS uuid),
                                CAST(:registration_older AS uuid),
                                CAST(:other_taxpayer AS uuid)
                            )
                            """,
                        ),
                        cleanup_params,
                    )
                    session.execute(
                        text(
                            """
                            DELETE FROM applications
                            WHERE id IN (
                                CAST(:possibility_newer AS uuid),
                                CAST(:possibility_older AS uuid),
                                CAST(:registration_newer AS uuid),
                                CAST(:registration_older AS uuid),
                                CAST(:other_taxpayer AS uuid)
                            )
                            """,
                        ),
                        cleanup_params,
                    )
                    session.commit()
                except BaseException as error:
                    cleanup_error = error
                    session.rollback()

                try:
                    unlock_backend_pid = int(
                        session.execute(text("SELECT pg_backend_pid()")).scalar_one(),
                    )
                    assert unlock_backend_pid == lock_backend_pid, "Advisory lock должен освобождаться тем же backend"
                    unlocked = session.execute(
                        text(
                            "SELECT pg_advisory_unlock(hashtext('ausn_qa:application_listing'))",
                        ),
                    ).scalar_one()
                    assert unlocked is True, "Advisory lock не был освобождён"
                    session.commit()
                except BaseException as error:
                    unlock_error = error
                    session.rollback()

                if cleanup_error is not None and unlock_error is not None:
                    raise BaseExceptionGroup(
                        "Ошибки cleanup и освобождения advisory lock",
                        [cleanup_error, unlock_error],
                    )
                if cleanup_error is not None:
                    raise cleanup_error
                if unlock_error is not None:
                    raise unlock_error


@allure.feature("Application Listing")
@allure.story("Изоляция и порядок списка заявлений")
@pytest.mark.integration
def test_list_returns_only_owned_applications_in_descending_order(
    http_client: HttpClient,
    auth_token_unregistered_ip: str,
    owned_application_rows: OwnedApplicationIds,
) -> None:
    response = http_client.get(
        url=APPLICATION_URL,
        headers=_auth_headers(auth_token_unregistered_ip),
        params=DATE_WINDOW,
    )

    assert response.status_code == 200
    body = response.json()
    _assert_page_envelope(
        body,
        expected_ids=owned_application_rows.all_for_current_taxpayer,
        current_page=0,
        page_size=20,
        total_items=4,
        total_pages=1,
    )
    assert owned_application_rows.other_taxpayer not in {item["id"] for item in body["content"]}


@allure.feature("Application Listing")
@allure.story("Фильтрация списка по типу")
@pytest.mark.integration
@pytest.mark.parametrize(
    "application_type",
    ["POSSIBILITY_TAXPAYER", "REGISTRATION_APPLICATION"],
)
def test_list_filters_owned_applications_by_type(
    http_client: HttpClient,
    auth_token_unregistered_ip: str,
    owned_application_rows: OwnedApplicationIds,
    application_type: str,
) -> None:
    response = http_client.get(
        url=APPLICATION_URL,
        headers=_auth_headers(auth_token_unregistered_ip),
        params={**DATE_WINDOW, "type": application_type},
    )

    assert response.status_code == 200
    expected_ids = owned_application_rows.for_type(application_type)
    _assert_page_envelope(
        response.json(),
        expected_ids=expected_ids,
        current_page=0,
        page_size=20,
        total_items=2,
        total_pages=1,
    )
    assert {item["type"] for item in response.json()["content"]} == {application_type}


@allure.feature("Application Listing")
@allure.story("Постраничная выдача заявлений")
@pytest.mark.integration
def test_list_paginates_possibility_applications_consistently(
    http_client: HttpClient,
    auth_token_unregistered_ip: str,
    owned_application_rows: OwnedApplicationIds,
) -> None:
    common_params = {
        **DATE_WINDOW,
        "type": "POSSIBILITY_TAXPAYER",
        "pageSize": 1,
    }

    page_zero = http_client.get(
        url=APPLICATION_URL,
        headers=_auth_headers(auth_token_unregistered_ip),
        params={**common_params, "page": 0},
    )
    page_one = http_client.get(
        url=APPLICATION_URL,
        headers=_auth_headers(auth_token_unregistered_ip),
        params={**common_params, "page": 1},
    )

    assert page_zero.status_code == 200
    assert page_one.status_code == 200
    _assert_page_envelope(
        page_zero.json(),
        expected_ids=[owned_application_rows.possibility_newer],
        current_page=0,
        page_size=1,
        total_items=2,
        total_pages=2,
    )
    _assert_page_envelope(
        page_one.json(),
        expected_ids=[owned_application_rows.possibility_older],
        current_page=1,
        page_size=1,
        total_items=2,
        total_pages=2,
    )


@allure.feature("Application Listing")
@allure.story("Валидация типа заявления")
@pytest.mark.smoke
def test_list_rejects_unknown_application_type(
    http_client: HttpClient,
    auth_token_unregistered_ip: str,
) -> None:
    response = http_client.get(
        url=APPLICATION_URL,
        headers=_auth_headers(auth_token_unregistered_ip),
        params={"type": "UNKNOWN_APPLICATION_TYPE"},
    )

    assert response.status_code == 400


@allure.feature("Application Listing")
@allure.story("Валидация пагинации")
@pytest.mark.smoke
@pytest.mark.parametrize("params", [{"page": -1}, {"pageSize": 0}])
def test_list_rejects_invalid_pagination(
    http_client: HttpClient,
    auth_token_unregistered_ip: str,
    params: dict[str, int],
) -> None:
    response = http_client.get(
        url=APPLICATION_URL,
        headers=_auth_headers(auth_token_unregistered_ip),
        params=params,
    )

    assert response.status_code == 400


@allure.feature("Application Listing")
@allure.story("Обязательная авторизация")
@pytest.mark.smoke
def test_list_requires_authorization(http_client: HttpClient) -> None:
    response = http_client.get(
        url=APPLICATION_URL,
        headers={"Accept": "application/json"},
    )

    assert response.status_code == 401


@allure.feature("Application Listing")
@allure.story("BIND_PARTNER-ошибка без кода ФНС")
@pytest.mark.integration
def test_bind_partner_error_description_excludes_fns_code(
    http_client: HttpClient,
    auth_token_unregistered_ip: str,
    bind_partner_error_application_id: str,
) -> None:
    """Контракт должен исключить технический код ФНС из описания ошибки."""
    detail = http_client.get(
        url=f"{APPLICATION_URL}/{bind_partner_error_application_id}",
        headers=_auth_headers(auth_token_unregistered_ip),
    )

    assert detail.status_code == 200
    assert detail.json()["type"] == "BIND_PARTNER"
    assert detail.json()["status"] == "ERROR"
    assert detail.json()["responseInfo"]["errorDescription"] == "Налогоплательщик не поставлен на учёт"

    listing = http_client.get(
        url=APPLICATION_URL,
        headers=_auth_headers(auth_token_unregistered_ip),
        params={"type": "BIND_PARTNER", "page": 0, "pageSize": 100},
    )

    assert listing.status_code == 200
    item = next(
        (item for item in listing.json()["content"] if item["id"] == bind_partner_error_application_id),
        None,
    )
    assert item is not None, f"Заявка {bind_partner_error_application_id} отсутствует на первой странице списка"
    assert item["responseInfo"]["errorDescription"] == "Налогоплательщик не поставлен на учёт"
