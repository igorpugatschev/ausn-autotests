"""
API tests for taxpayer contact person info status.

Contract sources:
- Jira PKAUSN-1735: contact data may be absent until FNS taxpayer status arrives.
- Jira PKAUSN-1778: GET /api/v1/taxpayer exposes contactPersonInfoUpdateStatus=INIT
  so the frontend can show the warning banner and block contact editing.
- ausn-front-module TaxpayerService/TaxpayerMapper and TaxpayerControllerIntegrationTest.
"""

from typing import Any

import allure
import pytest
from sqlalchemy import text

from src.clients.api import HttpClient
from src.clients.database import DatabaseSession


BASE_URL = "/api/v1/taxpayer"
CONTACT_FIELDS = ("lastName", "firstName", "patronymic", "phone", "email")


@pytest.fixture
def taxpayer_row_snapshot(front_db_session: DatabaseSession, inn_ip: str) -> dict[str, Any]:
    """Snapshot mutable taxpayer contact fields and restore them after the test."""
    with front_db_session.session() as session:
        row = (
            session.execute(
                text(
                    """
                SELECT last_name, first_name, patronymic, phone, email,
                       contact_person_info_update_status
                FROM taxpayers
                WHERE inn = :inn
                """,
                ),
                {"inn": inn_ip},
            )
            .mappings()
            .first()
        )

    if row is None:
        pytest.skip(f"В front-module.taxpayers нет тестового налогоплательщика inn={inn_ip}")

    snapshot = dict(row)
    try:
        yield snapshot
    finally:
        with front_db_session.session() as session:
            session.execute(
                text(
                    """
                    UPDATE taxpayers
                    SET last_name = :last_name,
                        first_name = :first_name,
                        patronymic = :patronymic,
                        phone = :phone,
                        email = :email,
                        contact_person_info_update_status = :contact_person_info_update_status,
                        updated_at = now()
                    WHERE inn = :inn
                    """,
                ),
                snapshot | {"inn": inn_ip},
            )
            session.commit()


def _set_contact_status(
    front_db_session: DatabaseSession,
    inn: str,
    status: str,
    *,
    empty_contacts: bool,
) -> None:
    contact_values = {
        "last_name": None if empty_contacts else "Тестов",
        "first_name": None if empty_contacts else "Контакт",
        "patronymic": None if empty_contacts else "Фнсович",
        "phone": None if empty_contacts else "+79997776655",
        "email": None if empty_contacts else "contact-info-status@example.com",
    }
    with front_db_session.session() as session:
        session.execute(
            text(
                """
                UPDATE taxpayers
                SET last_name = :last_name,
                    first_name = :first_name,
                    patronymic = :patronymic,
                    phone = :phone,
                    email = :email,
                    contact_person_info_update_status = :status,
                    updated_at = now()
                WHERE inn = :inn
                """,
            ),
            contact_values | {"status": status, "inn": inn},
        )
        session.commit()


@allure.feature("UC-17 Profile")
@allure.story("PKAUSN-1735/1778 - status kontaktnykh dannykh nalogoplatelschika")
@pytest.mark.uc17
@pytest.mark.rest_api
@pytest.mark.pkausn_1735
@pytest.mark.pkausn_1778
class TestTaxpayerContactPersonInfoStatus:
    """Checks GET /api/v1/taxpayer contract for contactPersonInfoUpdateStatus."""

    @allure.title("TC-1735-01: INIT vozvraschaetsya v profile, kontaktnye dannye pustye")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_taxpayer_profile_returns_init_without_contact_data(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
        front_db_session: DatabaseSession,
        inn_ip: str,
        taxpayer_row_snapshot: dict[str, Any],
    ) -> None:
        """When FNS contact data has not arrived yet, API must expose INIT and no contacts."""
        _set_contact_status(front_db_session, inn_ip, "INIT", empty_contacts=True)

        response = http_client.get(BASE_URL, headers=auth_headers)

        assert response.status_code == 200
        body = response.json()
        assert body["inn"] == inn_ip
        assert body["contactPersonInfoUpdateStatus"] == "INIT"
        for field in CONTACT_FIELDS:
            assert body.get(field) in (None, ""), f"{field} должен быть пустым при INIT"

    @allure.title("TC-1735-02: CONFIRMED vozvraschaet zapolnennye kontaktnye dannye")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_taxpayer_profile_returns_confirmed_contact_data(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
        front_db_session: DatabaseSession,
        inn_ip: str,
        taxpayer_row_snapshot: dict[str, Any],
    ) -> None:
        """After FNS taxpayer status arrives, API must expose CONFIRMED and contact fields."""
        _set_contact_status(front_db_session, inn_ip, "CONFIRMED", empty_contacts=False)

        response = http_client.get(BASE_URL, headers=auth_headers)

        assert response.status_code == 200
        body = response.json()
        assert body["inn"] == inn_ip
        assert body["contactPersonInfoUpdateStatus"] == "CONFIRMED"
        assert body["lastName"] == "Тестов"
        assert body["firstName"] == "Контакт"
        assert body["patronymic"] == "Фнсович"
        assert body["phone"] == "+79997776655"
        assert body["email"] == "contact-info-status@example.com"
