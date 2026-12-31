"""Функциональная регрессия стадии лэндинга в ответе авторизации."""

from __future__ import annotations

import base64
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

from src.clients.api import HttpClient
from src.clients.database import DatabaseSession
from src.config.settings import settings


AUTH_URL = "/api/v1/auth"
LANDING_STAGES = {
    "START",
    "POSSIBILITY_PROCESSING",
    "POSSIBILITY_SUCCESS",
    "REGISTRATION_PROCESSING",
    "REGISTERED",
}

pytestmark = [pytest.mark.rest_api, pytest.mark.integration, pytest.mark.uc0]


@dataclass(frozen=True)
class ApplicationState:
    """Состояние заявки, необходимое для расчёта стадии лэндинга."""

    application_type: str
    request_status: str
    created_at: datetime


@dataclass(frozen=True)
class LandingStageCase:
    """Изолированные записи налогоплательщика и его заявлений."""

    inn: str
    taxpayer_id: str
    application_ids: tuple[str, ...]


def _base64url_json(payload: dict[str, str]) -> str:
    raw = json.dumps(payload, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _client_data_jwt(inn: str) -> str:
    header = _base64url_json({"alg": "none"})
    payload = _base64url_json(
        {
            "inn": inn,
            "accounts": "111111",
            "accountsNumber": "1",
            "phone": "+79000000000",
        },
    )
    return f"{header}.{payload}."


def _auth_headers(inn: str) -> dict[str, str]:
    return {"X-Client-Data": _client_data_jwt(inn)}


def _unique_inn() -> str:
    return f"78{uuid.uuid4().int % 10**10:010d}"


@pytest.fixture
def front_http_client() -> Iterator[HttpClient]:
    client = HttpClient(base_url=settings.skb_url)
    try:
        yield client
    finally:
        client.close()


def _insert_landing_stage_case(
    front_db_session: DatabaseSession,
    *,
    application_states: tuple[ApplicationState, ...] = (),
    inn: str | None = None,
    status: str | None = None,
    is_client_with_account: bool = False,
    was_client_of_this_partner: bool = False,
    bind_date: datetime | None = None,
    unbind_date: datetime | None = None,
) -> LandingStageCase:
    case_inn = inn or _unique_inn()
    taxpayer_id = str(uuid.uuid4())
    application_ids = tuple(str(uuid.uuid4()) for _ in application_states)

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
                    NOW(),
                    NOW()
                )
                """,
            ),
            {
                "taxpayer_id": taxpayer_id,
                "inn": case_inn,
                "status": status,
                "is_client_with_account": is_client_with_account,
                "was_client_of_this_partner": was_client_of_this_partner,
                "bind_date": bind_date,
                "unbind_date": unbind_date,
            },
        )
        if application_states:
            rows = [
                {
                    "application_id": application_id,
                    "inn": case_inn,
                    "application_type": state.application_type,
                    "request_status": state.request_status,
                    "taxpayer_id": taxpayer_id,
                    "created_at": state.created_at,
                }
                for application_id, state in zip(application_ids, application_states, strict=True)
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
                        CAST(:application_id AS uuid),
                        :inn,
                        :request_status,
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

    return LandingStageCase(
        inn=case_inn,
        taxpayer_id=taxpayer_id,
        application_ids=application_ids,
    )


def _cleanup_landing_stage_case(
    front_db_session: DatabaseSession,
    case: LandingStageCase,
) -> None:
    with front_db_session.session() as session:
        session.execute(
            text("DELETE FROM application_history WHERE application_id = ANY(CAST(:ids AS uuid[]))"),
            {"ids": list(case.application_ids)},
        )
        session.execute(
            text("DELETE FROM applications WHERE id = ANY(CAST(:ids AS uuid[]))"),
            {"ids": list(case.application_ids)},
        )
        session.execute(
            text(
                """
                DELETE FROM taxpayers
                WHERE id = CAST(:taxpayer_id AS uuid)
                  AND inn = :inn
                """,
            ),
            {"taxpayer_id": case.taxpayer_id, "inn": case.inn},
        )
        session.commit()


@pytest.fixture
def landing_stage_cases(
    front_db_session: DatabaseSession,
) -> Iterator[list[LandingStageCase]]:
    cases: list[LandingStageCase] = []
    try:
        yield cases
    finally:
        for case in reversed(cases):
            _cleanup_landing_stage_case(front_db_session, case)


def _create_case(
    front_db_session: DatabaseSession,
    landing_stage_cases: list[LandingStageCase],
    **kwargs: Any,
) -> LandingStageCase:
    case = _insert_landing_stage_case(front_db_session, **kwargs)
    landing_stage_cases.append(case)
    return case


def _application(
    application_type: str,
    request_status: str,
    *,
    day: int,
) -> ApplicationState:
    return ApplicationState(
        application_type=application_type,
        request_status=request_status,
        created_at=datetime(2098, 1, day, 10, tzinfo=UTC),
    )


def _get_auth(
    front_http_client: HttpClient,
    case: LandingStageCase,
) -> dict[str, Any]:
    response = front_http_client.get(AUTH_URL, headers=_auth_headers(case.inn))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["inn"] == case.inn
    return body


@allure.feature("Landing")
@allure.story("Landing stage from current taxpayer applications")
@pytest.mark.parametrize(
    ("application_states", "expected_stage"),
    [
        pytest.param((), "START", id="no-applications"),
        pytest.param(
            (_application("POSSIBILITY_TAXPAYER", "PROCESSING", day=1),),
            "POSSIBILITY_PROCESSING",
            id="latest-possibility-processing",
        ),
        pytest.param(
            (
                _application("POSSIBILITY_TAXPAYER", "PROCESSING", day=1),
                _application("POSSIBILITY_TAXPAYER", "SUCCESS", day=2),
            ),
            "POSSIBILITY_SUCCESS",
            id="latest-possibility-success",
        ),
        pytest.param(
            (
                _application("POSSIBILITY_TAXPAYER", "SUCCESS", day=1),
                _application("POSSIBILITY_TAXPAYER", "PROCESSING", day=2),
            ),
            "POSSIBILITY_PROCESSING",
            id="newer-possibility-processing-overrides-success",
        ),
        pytest.param(
            (
                _application("POSSIBILITY_TAXPAYER", "SUCCESS", day=1),
                _application("POSSIBILITY_TAXPAYER", "ERROR", day=2),
            ),
            "START",
            id="newer-possibility-error-resets-stage",
        ),
        pytest.param(
            (
                _application("POSSIBILITY_TAXPAYER", "SUCCESS", day=1),
                _application("REGISTRATION_APPLICATION", "ERROR", day=2),
            ),
            "POSSIBILITY_SUCCESS",
            id="registration-error-preserves-possibility-success",
        ),
        pytest.param(
            (
                _application("POSSIBILITY_TAXPAYER", "SUCCESS", day=2),
                _application("REGISTRATION_APPLICATION", "PROCESSING", day=1),
            ),
            "REGISTRATION_PROCESSING",
            id="registration-processing-priority",
        ),
        pytest.param(
            (
                _application("POSSIBILITY_TAXPAYER", "PROCESSING", day=3),
                _application("REGISTRATION_APPLICATION", "PROCESSING", day=2),
                _application("REGISTRATION_APPLICATION", "SUCCESS", day=1),
            ),
            "REGISTERED",
            id="registration-success-priority",
        ),
    ],
)
def test_bank_client_receives_stage_from_current_application_state(
    front_http_client: HttpClient,
    front_db_session: DatabaseSession,
    landing_stage_cases: list[LandingStageCase],
    application_states: tuple[ApplicationState, ...],
    expected_stage: str,
) -> None:
    case = _create_case(
        front_db_session,
        landing_stage_cases,
        application_states=application_states,
        bind_date=datetime(2097, 12, 1, tzinfo=UTC),
    )

    body = _get_auth(front_http_client, case)

    assert body["roles"] == ["BANK_CLIENT"]
    assert body["stage"] in LANDING_STAGES
    assert body["stage"] == expected_stage
    assert isinstance(body["permissions"], list)
    if "violationsInfo" in body:
        assert isinstance(body["violationsInfo"], dict)


@allure.feature("Landing")
@allure.story("Landing stage isolation by taxpayer INN")
def test_stage_ignores_other_taxpayer_and_unrelated_application_types(
    front_http_client: HttpClient,
    front_db_session: DatabaseSession,
    landing_stage_cases: list[LandingStageCase],
) -> None:
    current = _create_case(
        front_db_session,
        landing_stage_cases,
        application_states=(_application("UNREGISTRATION", "SUCCESS", day=2),),
        bind_date=datetime(2097, 12, 1, tzinfo=UTC),
    )
    _create_case(
        front_db_session,
        landing_stage_cases,
        application_states=(_application("REGISTRATION_APPLICATION", "SUCCESS", day=3),),
        bind_date=datetime(2097, 12, 1, tzinfo=UTC),
    )

    body = _get_auth(front_http_client, current)

    assert body["roles"] == ["BANK_CLIENT"]
    assert body["stage"] == "START"


@allure.feature("Landing")
@allure.story("Landing stage access for bank clients")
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
        pytest.param(None, False, False, None, None, "GUEST", id="guest"),
        pytest.param(
            "IS_IN_AUSN",
            False,
            False,
            datetime(2097, 12, 1, tzinfo=UTC),
            None,
            "AUSN_FULL",
            id="ausn-full",
        ),
        pytest.param(
            "WAS_IN_AUSN",
            False,
            False,
            datetime(2097, 12, 1, tzinfo=UTC),
            None,
            "BOUND_BANK_CLIENT",
            id="bound-bank-client",
        ),
        pytest.param(
            "IS_IN_AUSN",
            False,
            True,
            None,
            datetime(2097, 12, 2, tzinfo=UTC).replace(tzinfo=None),
            "EX_BANK_CLIENT",
            id="ex-bank-client",
        ),
    ],
)
def test_non_bank_client_does_not_receive_stage(
    front_http_client: HttpClient,
    front_db_session: DatabaseSession,
    landing_stage_cases: list[LandingStageCase],
    status: str | None,
    is_client_with_account: bool,
    was_client_of_this_partner: bool,
    bind_date: datetime | None,
    unbind_date: datetime | None,
    expected_role: str,
) -> None:
    case = _create_case(
        front_db_session,
        landing_stage_cases,
        application_states=(_application("REGISTRATION_APPLICATION", "SUCCESS", day=1),),
        status=status,
        is_client_with_account=is_client_with_account,
        was_client_of_this_partner=was_client_of_this_partner,
        bind_date=bind_date,
        unbind_date=unbind_date,
    )

    body = _get_auth(front_http_client, case)

    assert body["roles"] == [expected_role]
    assert "stage" not in body
