"""
PKAUSN-1700: Тесты на сохранение response_body в message_requests.

Изменения в бэкенде:
- Добавлена колонка response_body (jsonb) в таблицу message_requests
- После SUCCESS/ERROR сохраняется JSON с данными ответа
- Убрана проверка прав перед отправкой в front-module
"""

from __future__ import annotations

import time
import uuid
from itertools import count
from typing import Any

import allure
import pytest
from httpx import Response
from sqlalchemy import text

from src.clients.api import HttpClient
from src.clients.database import DatabaseSession


TOOLING_PREFIX = "/v1/tooling"
FORCE_GRANTED_PERMISSIONS_URL = f"{TOOLING_PREFIX}/force-granted-permissions-request"
MESSAGE_REQUEST_TYPE = "GRANTED_PERMISSIONS_GET"
MESSAGE_REQUEST_POLL_INTERVAL_SECONDS = 1.0
MESSAGE_REQUEST_COMPLETION_TIMEOUT_SECONDS = 30
_INVALID_INN_COUNTER = count(start=uuid.uuid4().int % 10_000_000_000)


def _normalize_status(value: Any) -> str:
    return str(value).strip().upper()


def _list_message_requests_for_inn(core_db_session: DatabaseSession, inn: str) -> list[dict[str, Any]]:
    query = text(
        """
        SELECT id, status, response_body, created_date
        FROM message_requests
        WHERE type = :request_type
          AND params = to_jsonb(CAST(:inn AS text))
        ORDER BY created_date DESC, id DESC
        """
    )
    with core_db_session.session() as session:
        return list(
            session.execute(
                query,
                {"request_type": MESSAGE_REQUEST_TYPE, "inn": inn},
            )
            .mappings()
            .all()
        )


def wait_for_message_request(
    core_db_session: DatabaseSession,
    request_id: str,
    expected_statuses: tuple[str, ...],
    timeout: int,
) -> dict[str, Any]:
    normalized_statuses = tuple(_normalize_status(status) for status in expected_statuses)
    query = text(
        """
        SELECT id, status, response_body
        FROM message_requests
        WHERE id = :request_id
        """
    )
    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:
        with core_db_session.session() as session:
            row = session.execute(query, {"request_id": request_id}).mappings().first()

        if (
            row is not None
            and str(row.get("id")) == request_id
            and _normalize_status(row.get("status")) in normalized_statuses
        ):
            return dict(row)

        time.sleep(MESSAGE_REQUEST_POLL_INTERVAL_SECONDS)

    pytest.fail(
        f"message_request id={request_id} did not reach statuses={normalized_statuses} within {timeout}s",
    )


def _get_new_message_request_id(
    core_db_session: DatabaseSession,
    inn: str,
    existing_request_ids: set[str],
) -> str:
    rows = _list_message_requests_for_inn(core_db_session, inn)
    new_ids = [str(row["id"]) for row in rows if str(row["id"]) not in existing_request_ids]
    if len(new_ids) != 1:
        pytest.fail(
            f"Correlation gap for inn={inn}: expected exactly one new {MESSAGE_REQUEST_TYPE} row, "
            f"found {len(new_ids)} ids={new_ids}; existing_request_ids={sorted(existing_request_ids)}",
        )
    return new_ids[0]


def _calculate_inn_check_digit(digits: str, weights: tuple[int, ...]) -> int:
    return sum(weight * int(digit) for weight, digit in zip(weights, digits, strict=True)) % 11 % 10


def _make_unique_invalid_inn() -> str:
    base = f"{next(_INVALID_INN_COUNTER) % 10_000_000_000:010d}"
    check_11 = _calculate_inn_check_digit(base, (7, 2, 4, 10, 3, 5, 9, 4, 6, 8))
    valid_inn = f"{base}{check_11}"
    check_12 = _calculate_inn_check_digit(valid_inn, (3, 7, 2, 4, 10, 3, 5, 9, 4, 6, 8))
    invalid_check_12 = (check_12 + 1) % 10
    return f"{valid_inn}{invalid_check_12}"


@allure.feature("PKAUSN-1700 Response Body")
@allure.story("Sokhranenie response_body v message_requests")
@pytest.mark.pkausn_1700
@pytest.mark.rest_api
@pytest.mark.smoke
class TestPKAUSN1700MessageRequestsResponseBody:
    """Тесты для проверки сохранения response_body в таблице message_requests."""

    @allure.title("TC-1700_01: response_body zapolnyaetsya posle SUCCESS")
    @allure.description(
        "Posle uspeshnoy obrabotki message_request v kolonke response_body dolzhen byt JSON s dannymi otveta",
    )
    def test_response_body_after_success(
        self,
        tooling_http_client: HttpClient,
        core_db_session: DatabaseSession,
        tooling_headers: dict[str, str],
        inn_registered_ip: str,
    ) -> None:
        """Проверяет заполнение response_body после SUCCESS."""
        existing_request_ids = {
            str(row["id"]) for row in _list_message_requests_for_inn(core_db_session, inn_registered_ip)
        }
        payload = {"inn": inn_registered_ip}

        response: Response = tooling_http_client.post(
            url=FORCE_GRANTED_PERMISSIONS_URL,
            headers=tooling_headers,
            json=payload,
        )

        assert response.status_code == 200, (
            f"Ожидался HTTP 200 для {FORCE_GRANTED_PERMISSIONS_URL}, "
            f"получен {response.status_code}: {response.text[:200]}"
        )

        request_id = _get_new_message_request_id(
            core_db_session,
            inn_registered_ip,
            existing_request_ids=existing_request_ids,
        )
        row = wait_for_message_request(
            core_db_session,
            request_id,
            expected_statuses=("SUCCESS",),
            timeout=MESSAGE_REQUEST_COMPLETION_TIMEOUT_SECONDS,
        )

        assert row["response_body"] is not None, (
            f"response_body должен быть заполнен после SUCCESS, request_id={request_id}, row={row}"
        )
        assert row["response_body"]["type"] == "RESULT", row["response_body"]
        assert "messagesList" in row["response_body"], row["response_body"]

    @allure.title("TC-1700_02: response_body zapolnyaetsya posle ERROR")
    @allure.description(
        "Pri oshibke obrabotki v response_body dolzhna byt informatsiya ob oshibke (ErrorReport)",
    )
    def test_response_body_after_error(
        self,
        tooling_http_client: HttpClient,
        core_db_session: DatabaseSession,
        tooling_headers: dict[str, str],
    ) -> None:
        """Проверяет заполнение response_body после ERROR."""
        invalid_inn = _make_unique_invalid_inn()
        existing_request_ids = {str(row["id"]) for row in _list_message_requests_for_inn(core_db_session, invalid_inn)}
        payload = {"inn": invalid_inn}

        response: Response = tooling_http_client.post(
            url=FORCE_GRANTED_PERMISSIONS_URL,
            headers=tooling_headers,
            json=payload,
        )

        assert response.status_code == 200, (
            f"Ожидался HTTP 200 для error-сценария {FORCE_GRANTED_PERMISSIONS_URL}, "
            f"получен {response.status_code}: {response.text[:200]}"
        )

        request_id = _get_new_message_request_id(
            core_db_session,
            invalid_inn,
            existing_request_ids=existing_request_ids,
        )
        row = wait_for_message_request(
            core_db_session,
            request_id,
            expected_statuses=("ERROR",),
            timeout=MESSAGE_REQUEST_COMPLETION_TIMEOUT_SECONDS,
        )

        assert row["response_body"] is not None, (
            f"response_body должен содержать информацию об ошибке, request_id={request_id}, row={row}"
        )
        assert row["response_body"]["type"] == "ERROR", row["response_body"]
        assert "error" in row["response_body"], row["response_body"]
        assert row["response_body"]["error"].get("code"), row["response_body"]
        assert row["response_body"]["error"].get("message"), row["response_body"]

    @allure.title("TC-1700_03: Prava otpravlyayutsya bez proverki raskhozhdeniy")
    @allure.description(
        "changePermission otpravlyaetsya v Kafka bez predvaritelnoy proverki raskhozhdeniy prav mezhdu core i front-module",
    )
    def test_permissions_sent_without_validation(
        self,
        tooling_http_client: HttpClient,
        tooling_headers: dict[str, str],
        inn_registered_ip: str,
    ) -> None:
        """Проверяет отправку прав без validate."""
        payload = {"inn": inn_registered_ip}

        response: Response = tooling_http_client.post(
            url=FORCE_GRANTED_PERMISSIONS_URL,
            headers=tooling_headers,
            json=payload,
        )

        assert response.status_code == 200, (
            f"Ожидался HTTP 200 без предварительной валидации прав, "
            f"получен {response.status_code}: {response.text[:200]}"
        )
