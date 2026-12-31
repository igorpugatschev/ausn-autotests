"""Регрессия авторизации и ролей по состоянию привязки налогоплательщика."""

from __future__ import annotations

import base64
import json
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC
from datetime import datetime
from typing import Any

import pytest
from sqlalchemy import text

from src.clients.api import HttpClient
from src.clients.database import DatabaseSession
from src.config.settings import settings


pytestmark = [pytest.mark.rest_api]

AUTH_URL = "/api/v1/auth"
BOUND_AT = datetime(2026, 7, 14, 10, 0, tzinfo=UTC)
UNBOUND_AT = datetime(2026, 7, 15, 10, 0, tzinfo=UTC)
STATE_FIELDS = (
    "status",
    "is_client_with_account",
    "was_client_of_this_partner",
    "bind_date",
    "unbind_date",
)


@dataclass(frozen=True)
class TaxpayerRow:
    """Точная ссылка на созданную тестом строку для последующей очистки."""

    inn: str
    taxpayer_id: str | None = None


def _base64url_json(payload: dict[str, str]) -> str:
    raw = json.dumps(payload, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _client_data_jwt(inn: str, phone: str, accounts_number: str = "1") -> str:
    """Собрать неподписанный JWT из данных клиента банка."""
    header = _base64url_json({"alg": "none"})
    payload = _base64url_json(
        {
            "inn": inn,
            "accounts": "111111",
            "accountsNumber": accounts_number,
            "phone": phone,
        },
    )
    return f"{header}.{payload}."


def _unique_inn() -> str:
    """Создать уникальный 12-значный ИНН для изолированного сценария."""
    return f"79{uuid.uuid4().int % 10**10:010d}"


def _auth_headers(inn: str, phone: str) -> dict[str, str]:
    return {"X-Client-Data": _client_data_jwt(inn, phone)}


@pytest.fixture
def front_http_client() -> Iterator[HttpClient]:
    client = HttpClient(base_url=settings.skb_url)
    try:
        yield client
    finally:
        client.close()


def _insert_taxpayer(
    front_db_session: DatabaseSession,
    tracked_rows: list[TaxpayerRow],
    *,
    inn: str,
    status: str | None,
    is_client_with_account: bool,
    was_client_of_this_partner: bool,
    bind_date: datetime | None,
    unbind_date: datetime | None,
    bank_phone: str | None = None,
) -> TaxpayerRow:
    taxpayer = TaxpayerRow(inn=inn, taxpayer_id=str(uuid.uuid4()))
    with front_db_session.session() as session:
        session.execute(
            text(
                """
                INSERT INTO taxpayers (
                    id,
                    inn,
                    status,
                    is_client_with_account,
                    was_client_of_this_partner,
                    bind_date,
                    unbind_date,
                    bank_phone,
                    created_at,
                    updated_at
                )
                VALUES (
                    CAST(:taxpayer_id AS uuid),
                    :inn,
                    :status,
                    :is_client_with_account,
                    :was_client_of_this_partner,
                    :bind_date,
                    :unbind_date,
                    :bank_phone,
                    NOW(),
                    NOW()
                )
                """,
            ),
            {
                "taxpayer_id": taxpayer.taxpayer_id,
                "inn": taxpayer.inn,
                "status": status,
                "is_client_with_account": is_client_with_account,
                "was_client_of_this_partner": was_client_of_this_partner,
                "bind_date": bind_date,
                "unbind_date": unbind_date,
                "bank_phone": bank_phone,
            },
        )
        session.commit()
    tracked_rows.append(taxpayer)
    return taxpayer


def _taxpayer_state(front_db_session: DatabaseSession, inn: str) -> dict[str, Any] | None:
    with front_db_session.session() as session:
        row = (
            session.execute(
                text(
                    """
                    SELECT
                        id,
                        inn,
                        status,
                        is_client_with_account,
                        was_client_of_this_partner,
                        bind_date,
                        unbind_date,
                        bank_phone
                    FROM taxpayers
                    WHERE inn = :inn
                    """,
                ),
                {"inn": inn},
            )
            .mappings()
            .one_or_none()
        )
    return dict(row) if row is not None else None


@pytest.fixture
def taxpayer_rows(front_db_session: DatabaseSession) -> Iterator[list[TaxpayerRow]]:
    """Удалить только строки с точными INN/UUID, созданные текущим тестом."""
    rows: list[TaxpayerRow] = []
    try:
        yield rows
    finally:
        with front_db_session.session() as session:
            for row in reversed(rows):
                if row.taxpayer_id is None:
                    session.execute(
                        text("DELETE FROM taxpayers WHERE inn = :inn"),
                        {"inn": row.inn},
                    )
                else:
                    session.execute(
                        text(
                            """
                            DELETE FROM taxpayers
                            WHERE id = CAST(:taxpayer_id AS uuid) AND inn = :inn
                            """,
                        ),
                        {"taxpayer_id": row.taxpayer_id, "inn": row.inn},
                    )
            session.commit()


def test_accounts_auth_creates_neutral_guest_and_saves_bank_phone(
    front_http_client: HttpClient,
    front_db_session: DatabaseSession,
    taxpayer_rows: list[TaxpayerRow],
) -> None:
    inn = _unique_inn()
    bank_phone = "+79000000001"
    taxpayer_rows.append(TaxpayerRow(inn=inn))

    response = front_http_client.get(AUTH_URL, headers=_auth_headers(inn, bank_phone))

    assert response.status_code == 200
    body = response.json()
    assert body["inn"] == inn
    assert body["roles"] == ["GUEST"]

    taxpayer = _taxpayer_state(front_db_session, inn)
    assert taxpayer is not None
    assert taxpayer["bank_phone"] == bank_phone
    assert taxpayer["status"] is None
    assert taxpayer["is_client_with_account"] is False
    assert taxpayer["was_client_of_this_partner"] is False
    assert taxpayer["bind_date"] is None
    assert taxpayer["unbind_date"] is None


def test_accounts_auth_updates_bank_phone_without_changing_binding_state(
    front_http_client: HttpClient,
    front_db_session: DatabaseSession,
    taxpayer_rows: list[TaxpayerRow],
) -> None:
    inn = _unique_inn()
    new_bank_phone = "+79000000002"
    _insert_taxpayer(
        front_db_session,
        taxpayer_rows,
        inn=inn,
        status="WAS_IN_AUSN",
        is_client_with_account=False,
        was_client_of_this_partner=False,
        bind_date=BOUND_AT,
        unbind_date=None,
        bank_phone="+79000000999",
    )
    before = _taxpayer_state(front_db_session, inn)
    assert before is not None
    binding_snapshot = {field: before[field] for field in STATE_FIELDS}

    response = front_http_client.get(AUTH_URL, headers=_auth_headers(inn, new_bank_phone))

    assert response.status_code == 200
    body = response.json()
    assert body["inn"] == inn
    assert body["roles"] == ["BOUND_BANK_CLIENT"]

    after = _taxpayer_state(front_db_session, inn)
    assert after is not None
    assert after["bank_phone"] == new_bank_phone
    assert {field: after[field] for field in STATE_FIELDS} == binding_snapshot


@pytest.mark.parametrize(
    (
        "status",
        "is_client_with_account",
        "was_client_of_this_partner",
        "bind_date",
        "unbind_date",
        "expected_role",
    ),
    [
        pytest.param("IS_IN_AUSN", False, False, BOUND_AT, None, "AUSN_FULL", id="bound-is-in-ausn"),
        pytest.param(None, False, False, BOUND_AT, None, "BANK_CLIENT", id="bound-no-status"),
        pytest.param(
            "WAS_IN_AUSN",
            False,
            False,
            BOUND_AT,
            None,
            "BOUND_BANK_CLIENT",
            id="bound-was-in-ausn",
        ),
        pytest.param(
            "WILL_BE_IN_AUSN",
            False,
            False,
            BOUND_AT,
            None,
            "BANK_CLIENT",
            id="bound-will-be-in-ausn",
        ),
        pytest.param(
            "IS_IN_AUSN",
            False,
            True,
            BOUND_AT,
            UNBOUND_AT,
            "EX_BANK_CLIENT",
            id="unbound-is-in-ausn",
        ),
        pytest.param(
            None,
            False,
            True,
            BOUND_AT,
            UNBOUND_AT,
            "EX_BANK_CLIENT",
            id="unbound-no-status",
        ),
        pytest.param(None, False, False, None, None, "GUEST", id="neutral-no-status"),
        pytest.param(None, True, False, None, None, "BANK_CLIENT", id="legacy-bound-no-status"),
    ],
)
def test_role_is_derived_from_binding_state(
    front_http_client: HttpClient,
    front_db_session: DatabaseSession,
    taxpayer_rows: list[TaxpayerRow],
    status: str | None,
    is_client_with_account: bool,
    was_client_of_this_partner: bool,
    bind_date: datetime | None,
    unbind_date: datetime | None,
    expected_role: str,
) -> None:
    inn = _unique_inn()
    bank_phone = "+79000000003"
    _insert_taxpayer(
        front_db_session,
        taxpayer_rows,
        inn=inn,
        status=status,
        is_client_with_account=is_client_with_account,
        was_client_of_this_partner=was_client_of_this_partner,
        bind_date=bind_date,
        unbind_date=unbind_date,
    )

    response = front_http_client.get(AUTH_URL, headers=_auth_headers(inn, bank_phone))

    assert response.status_code == 200
    body = response.json()
    assert body["inn"] == inn
    assert body["roles"] == [expected_role]
