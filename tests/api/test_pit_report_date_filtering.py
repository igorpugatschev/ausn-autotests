"""Фильтрация списка отчётов НДФЛ по одиночной границе даты."""

from __future__ import annotations

import base64
import json
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC
from datetime import datetime

import allure
import pytest
from sqlalchemy import text

from src.clients.api import HttpClient
from src.clients.database import DatabaseSession
from src.config.settings import settings


PIT_REPORT_URL = "/api/v1/pit-report"
BOUNDARY_DATE = "2096-06-15"

pytestmark = [pytest.mark.rest_api, pytest.mark.integration, pytest.mark.uc15]


@dataclass(frozen=True)
class OwnedPitReports:
    inn: str
    ids_by_date: dict[str, str]
    foreign_report_id: str
    search_tag: str


@pytest.fixture
def pit_report_http_client() -> Iterator[HttpClient]:
    client = HttpClient(base_url=settings.skb_url)
    try:
        yield client
    finally:
        client.close()


@pytest.fixture
def owned_pit_reports(
    front_db_session: DatabaseSession,
    inn_ip: str,
) -> Iterator[OwnedPitReports]:
    inn = inn_ip
    search_tag = f"pit-date-filter-{uuid.uuid4()}"
    foreign_taxpayer_id = str(uuid.uuid4())
    foreign_report_id = str(uuid.uuid4())
    foreign_inn = f"78{uuid.uuid4().int % 10**10:010d}"
    report_dates = {
        "2096-06-14": datetime(2096, 6, 14, 23, 59, 59, tzinfo=UTC).replace(tzinfo=None),
        BOUNDARY_DATE: datetime(2096, 6, 15, 23, 59, 59, tzinfo=UTC).replace(tzinfo=None),
        "2096-06-16": datetime(2096, 6, 16, 0, 0, 0, tzinfo=UTC).replace(tzinfo=None),
    }
    ids_by_date = {report_date: str(uuid.uuid4()) for report_date in report_dates}

    with front_db_session.session() as session:
        taxpayer_id = session.execute(
            text("SELECT id FROM taxpayers WHERE inn = :inn"),
            {"inn": inn},
        ).scalar_one()
        session.execute(
            text(
                """
                INSERT INTO taxpayers (
                    id, inn, status, is_client_with_account, was_client_of_this_partner,
                    created_at, updated_at
                )
                VALUES (
                    CAST(:id AS uuid), :inn, 'IS_IN_AUSN', false, false, NOW(), NOW()
                )
                """,
            ),
            {"id": foreign_taxpayer_id, "inn": foreign_inn},
        )
        rows = [
            {
                "id": ids_by_date[report_date],
                "taxpayer_id": str(taxpayer_id),
                "name": f"{search_tag} {report_date}",
                "created_at": created_at,
            }
            for report_date, created_at in report_dates.items()
        ]
        session.execute(
            text(
                """
                INSERT INTO pit_reports (
                    id, taxpayer_id, name, status, amount,
                    created_at, updated_at, last_modified_date
                )
                VALUES (
                    CAST(:id AS uuid), CAST(:taxpayer_id AS uuid), :name, 'CREATED', 0,
                    :created_at, :created_at, :created_at
                )
                """,
            ),
            rows,
        )
        session.execute(
            text(
                """
                INSERT INTO pit_reports (
                    id, taxpayer_id, name, status, amount,
                    created_at, updated_at, last_modified_date
                )
                VALUES (
                    CAST(:id AS uuid), CAST(:taxpayer_id AS uuid), :name, 'CREATED', 0,
                    :created_at, :created_at, :created_at
                )
                """,
            ),
            {
                "id": foreign_report_id,
                "taxpayer_id": foreign_taxpayer_id,
                "name": f"{search_tag} foreign",
                "created_at": report_dates[BOUNDARY_DATE],
            },
        )
        session.commit()

    owned = OwnedPitReports(
        inn=inn,
        ids_by_date=ids_by_date,
        foreign_report_id=foreign_report_id,
        search_tag=search_tag,
    )
    try:
        yield owned
    finally:
        with front_db_session.session() as session:
            session.execute(
                text("DELETE FROM pit_reports WHERE id = ANY(CAST(:ids AS uuid[]))"),
                {"ids": [*ids_by_date.values(), foreign_report_id]},
            )
            session.execute(
                text("DELETE FROM taxpayers WHERE id = CAST(:id AS uuid) AND inn = :inn"),
                {"id": foreign_taxpayer_id, "inn": foreign_inn},
            )
            session.commit()


def _base64url_json(payload: dict[str, str]) -> str:
    raw = json.dumps(payload, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _headers(inn: str) -> dict[str, str]:
    header = _base64url_json({"alg": "none"})
    payload = _base64url_json(
        {"inn": inn, "accounts": "111111", "accountsNumber": "1", "phone": "+79000000000"},
    )
    return {"X-Client-Data": f"{header}.{payload}.", "Accept": "application/json"}


@allure.feature("PIT Reports")
@allure.story("List filtering by a single date boundary")
@pytest.mark.parametrize(
    ("parameter", "expected_dates", "excluded_date"),
    [
        pytest.param(
            "dateFrom",
            {BOUNDARY_DATE, "2096-06-16"},
            "2096-06-14",
            id="inclusive-date-from",
        ),
        pytest.param(
            "dateTo",
            {"2096-06-14", BOUNDARY_DATE},
            "2096-06-16",
            id="inclusive-date-to",
        ),
    ],
)
def test_pit_report_list_filters_by_single_date_boundary(
    pit_report_http_client: HttpClient,
    owned_pit_reports: OwnedPitReports,
    parameter: str,
    expected_dates: set[str],
    excluded_date: str,
) -> None:
    response = pit_report_http_client.get(
        PIT_REPORT_URL,
        headers=_headers(owned_pit_reports.inn),
        params={
            parameter: BOUNDARY_DATE,
            "search": owned_pit_reports.search_tag,
            "page": 0,
            "pageSize": 10,
        },
    )

    assert response.status_code == 200, response.text
    body = response.json()
    content = body["content"]

    owned_ids = set(owned_pit_reports.ids_by_date.values())
    owned_items = [item for item in content if item["reportId"] in owned_ids]
    expected_mapping = {owned_pit_reports.ids_by_date[report_date]: report_date for report_date in expected_dates}
    assert {item["reportId"]: item["reportDate"] for item in owned_items} == expected_mapping
    assert owned_pit_reports.ids_by_date[excluded_date] not in {item["reportId"] for item in content}
    assert owned_pit_reports.foreign_report_id not in {item["reportId"] for item in content}

    for item in content:
        report_date = item["reportDate"]
        if parameter == "dateFrom":
            assert report_date >= BOUNDARY_DATE
        else:
            assert report_date <= BOUNDARY_DATE
