"""Ожидаемая дата снятия в истории заявлений."""

from __future__ import annotations

import base64
import json
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC
from datetime import date
from datetime import datetime

import allure
import pytest
from sqlalchemy import text

from src.clients.api import HttpClient
from src.clients.database import DatabaseSession
from src.config.settings import settings


pytestmark = [pytest.mark.rest_api, pytest.mark.integration, pytest.mark.uc19]


@dataclass(frozen=True)
class TaxpayerCase:
    inn: str
    taxpayer_id: str
    info_id: str
    application_ids: list[str]


def _b64(payload: dict[str, str]) -> str:
    return base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode().rstrip("=")


def _headers(inn: str) -> dict[str, str]:
    token = (
        f"{_b64({'alg': 'none'})}."
        f"{_b64({'inn': inn, 'accounts': '111111', 'accountsNumber': '1', 'phone': '+79000000000'})}."
    )
    return {"X-Client-Data": token}


@pytest.fixture
def front_client() -> Iterator[HttpClient]:
    client = HttpClient(base_url=settings.skb_url)
    try:
        yield client
    finally:
        client.close()


@pytest.fixture
def taxpayer_case(front_db_session: DatabaseSession) -> Iterator[TaxpayerCase]:
    case = TaxpayerCase(
        inn=f"78{uuid.uuid4().int % 10**10:010d}",
        taxpayer_id=str(uuid.uuid4()),
        info_id=str(uuid.uuid4()),
        application_ids=[],
    )
    with front_db_session.session() as session:
        session.execute(
            text(
                """
                INSERT INTO taxpayers (
                    id, inn, status, registration_time, is_client_with_account,
                    was_client_of_this_partner, created_at, updated_at
                ) VALUES (
                    CAST(:id AS uuid), :inn, 'IS_IN_AUSN', '2026-04-17', true, false, NOW(), NOW()
                )
                """
            ),
            {"id": case.taxpayer_id, "inn": case.inn},
        )
        session.execute(
            text(
                """
                INSERT INTO applications_ip_information (
                    id, inn, last_name, first_name, patronymic, created_at, updated_at
                ) VALUES (CAST(:id AS uuid), :inn, 'Тестов', 'Тест', 'Тестович', NOW(), NOW())
                """
            ),
            {"id": case.info_id, "inn": case.inn},
        )
        session.commit()
    try:
        yield case
    finally:
        with front_db_session.session() as session:
            session.execute(
                text("DELETE FROM application_history WHERE application_id = ANY(CAST(:ids AS uuid[]))"),
                {"ids": case.application_ids},
            )
            session.execute(
                text("DELETE FROM applications WHERE id = ANY(CAST(:ids AS uuid[]))"),
                {"ids": case.application_ids},
            )
            session.execute(
                text("DELETE FROM applications_ip_information WHERE id = CAST(:id AS uuid)"), {"id": case.info_id}
            )
            session.execute(
                text("DELETE FROM taxpayers WHERE id = CAST(:id AS uuid) AND inn = :inn"),
                {"id": case.taxpayer_id, "inn": case.inn},
            )
            session.commit()


def _assert_api_dates(client: HttpClient, case: TaxpayerCase, application_id: str, expected: str | None) -> None:
    detail = client.get(f"/api/v1/application/{application_id}", headers=_headers(case.inn))
    assert detail.status_code == 200, detail.text
    assert detail.json()["requestInfo"].get("unregistrationDate") == expected

    listing = client.get(
        "/api/v1/application",
        headers=_headers(case.inn),
        params={"type": "UNREGISTRATION", "page": 0, "pageSize": 100},
    )
    assert listing.status_code == 200, listing.text
    item = next(item for item in listing.json()["content"] if item["id"] == application_id)
    assert item["requestInfo"].get("unregistrationDate") == expected


@allure.feature("AUSN Unregistration")
@allure.story("Expected unregistration date calculation and persistence")
@pytest.mark.parametrize(
    ("reason", "violation_date", "expected"),
    [
        pytest.param("OWN_FREE_WILL_NEW_TP", None, "2026-04-17", id="registration-date"),
        pytest.param(
            "OWN_FREE_WILL_NEXT_YEAR",
            None,
            None,
            id="next-year",
        ),
        pytest.param("RESTRICTIONS_VIOLATION", "2026-09-23", "2026-09-01", id="violation-month"),
    ],
)
def test_unregistration_date_is_saved_and_returned(
    front_client: HttpClient,
    front_db_session: DatabaseSession,
    taxpayer_case: TaxpayerCase,
    reason: str,
    violation_date: str | None,
    expected: str | None,
) -> None:
    payload = {
        "inn": taxpayer_case.inn,
        "reason": reason,
        "violationUnregistrationDate": violation_date,
        "violationCodes": ["101"] if violation_date else None,
        "usnRegister": 1,
        "taxObject": 1,
        "eshnRegister": 0,
    }
    response = front_client.post(
        "/api/v1/application/unregistration", headers=_headers(taxpayer_case.inn), json=payload
    )
    assert response.status_code == 200, response.text
    application_id = response.json()
    taxpayer_case.application_ids.append(application_id)

    with front_db_session.session() as session:
        stored = session.execute(
            text(
                """
                SELECT data ->> 'unregistrationDate' FROM application_history
                WHERE application_id = CAST(:id AS uuid) AND direction = 'REQUEST'
                """
            ),
            {"id": application_id},
        ).scalar_one()
    if reason == "OWN_FREE_WILL_NEXT_YEAR":
        assert stored is not None
        stored_date = date.fromisoformat(stored)
        assert (stored_date.month, stored_date.day) == (1, 1)
        expected = stored
    assert stored == expected
    _assert_api_dates(front_client, taxpayer_case, application_id, expected)


def _insert_legacy_application(
    front_db_session: DatabaseSession,
    case: TaxpayerCase,
    request_data: dict[str, object],
    created_at: datetime,
) -> str:
    application_id = str(uuid.uuid4())
    case.application_ids.append(application_id)
    with front_db_session.session() as session:
        session.execute(
            text(
                """
                INSERT INTO applications (
                    id, inn, request_status, application_type, request, taxpayer_id,
                    ip_information_id, created_at, updated_at
                ) VALUES (
                    CAST(:id AS uuid), :inn, 'SUCCESS', 'UNREGISTRATION', CAST(:data AS jsonb),
                    CAST(:taxpayer_id AS uuid), CAST(:info_id AS uuid), :created_at, :created_at
                )
                """
            ),
            {
                "id": application_id,
                "inn": case.inn,
                "data": json.dumps(request_data),
                "taxpayer_id": case.taxpayer_id,
                "info_id": case.info_id,
                "created_at": created_at,
            },
        )
        session.execute(
            text(
                """
                INSERT INTO application_history (
                    id, fns_app_id, application_id, type, direction, data, created_at
                ) VALUES (
                    CAST(:id AS uuid), CAST(:fns_id AS uuid), CAST(:application_id AS uuid),
                    'UNREGISTRATION_REQUEST', 'REQUEST', CAST(:data AS jsonb), :created_at
                )
                """
            ),
            {
                "id": str(uuid.uuid4()),
                "fns_id": str(uuid.uuid4()),
                "application_id": application_id,
                "data": json.dumps(request_data),
                "created_at": created_at,
            },
        )
        session.commit()
    return application_id


@allure.feature("AUSN Unregistration")
@allure.story("Expected date recovery from legacy history")
@pytest.mark.parametrize(
    ("reason", "violation_date", "created_at", "expected"),
    [
        pytest.param(
            "OWN_FREE_WILL_NEW_TP",
            None,
            datetime(2024, 6, 15, tzinfo=UTC),
            "2026-04-17",
            id="registration-date",
        ),
        pytest.param(
            "OWN_FREE_WILL_NEXT_YEAR",
            None,
            datetime(2022, 12, 20, tzinfo=UTC),
            "2023-01-01",
            id="historical-next-year",
        ),
        pytest.param(
            "RESTRICTIONS_VIOLATION",
            "2021-08-29",
            datetime(2021, 7, 1, tzinfo=UTC),
            "2021-08-01",
            id="violation-month",
        ),
    ],
)
def test_legacy_history_date_is_reconstructed_from_source_data(
    front_client: HttpClient,
    front_db_session: DatabaseSession,
    taxpayer_case: TaxpayerCase,
    reason: str,
    violation_date: str | None,
    created_at: datetime,
    expected: str,
) -> None:
    request_data = {
        "inn": taxpayer_case.inn,
        "reason": reason,
        "violationUnregistrationDate": violation_date,
    }
    application_id = _insert_legacy_application(front_db_session, taxpayer_case, request_data, created_at)

    _assert_api_dates(front_client, taxpayer_case, application_id, expected)


@allure.feature("AUSN Unregistration")
@allure.story("Persisted expected date precedence")
def test_stored_unregistration_date_has_priority_over_changed_source(
    front_client: HttpClient,
    front_db_session: DatabaseSession,
    taxpayer_case: TaxpayerCase,
) -> None:
    stored_date = "2020-02-03"
    request_data = {
        "inn": taxpayer_case.inn,
        "reason": "OWN_FREE_WILL_NEW_TP",
        "unregistrationDate": stored_date,
    }
    application_id = _insert_legacy_application(
        front_db_session,
        taxpayer_case,
        request_data,
        datetime(2024, 6, 15, tzinfo=UTC),
    )
    with front_db_session.session() as session:
        session.execute(
            text("UPDATE taxpayers SET registration_time = '2030-11-19' WHERE id = CAST(:id AS uuid)"),
            {"id": taxpayer_case.taxpayer_id},
        )
        session.commit()

    _assert_api_dates(front_client, taxpayer_case, application_id, stored_date)


@allure.feature("AUSN Unregistration")
@allure.story("Legacy history compatibility without expected date")
def test_legacy_history_without_source_date_returns_nullable_field(
    front_client: HttpClient,
    front_db_session: DatabaseSession,
    taxpayer_case: TaxpayerCase,
) -> None:
    request_data = {"inn": taxpayer_case.inn, "reason": "OWN_FREE_WILL_NEW_TP"}
    with front_db_session.session() as session:
        session.execute(
            text("UPDATE taxpayers SET registration_time = NULL WHERE id = CAST(:id AS uuid)"),
            {"id": taxpayer_case.taxpayer_id},
        )
        session.commit()

    application_id = _insert_legacy_application(
        front_db_session,
        taxpayer_case,
        request_data,
        datetime(2025, 5, 1, tzinfo=UTC),
    )

    _assert_api_dates(front_client, taxpayer_case, application_id, None)
