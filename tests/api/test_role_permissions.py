"""Проверки доступности API для ограниченных банковских ролей."""

from dataclasses import dataclass
from typing import Any

import allure
import pytest
from httpx import Response

from src.clients.api import HttpClient


UNKNOWN_ID = "00000000-0000-0000-0000-000000000021"


@dataclass(frozen=True)
class AccessCase:
    method: str
    path: str
    payload: dict[str, Any] | None = None

    @property
    def id(self) -> str:
        return f"{self.method}-{self.path}"


ALLOWED_ENDPOINTS = (
    AccessCase("GET", "/api/v1/employee"),
    AccessCase("GET", f"/api/v1/employee/{UNKNOWN_ID}"),
    AccessCase("POST", "/api/v1/employee", {}),
    AccessCase("PUT", f"/api/v1/employee/{UNKNOWN_ID}", {}),
    AccessCase("DELETE", f"/api/v1/employee/{UNKNOWN_ID}"),
    AccessCase("GET", "/api/v1/pit-report"),
    AccessCase("GET", f"/api/v1/pit-report/{UNKNOWN_ID}"),
    AccessCase("POST", "/api/v1/pit-report", {}),
    AccessCase("DELETE", f"/api/v1/pit-report/{UNKNOWN_ID}"),
    AccessCase("POST", f"/api/v1/pit-report/{UNKNOWN_ID}/send", {}),
    AccessCase("POST", f"/api/v1/pit-report/{UNKNOWN_ID}/calculate", {}),
    AccessCase("POST", f"/api/v1/pit-report/{UNKNOWN_ID}/employee", {}),
    AccessCase("POST", f"/api/v1/pit-report/{UNKNOWN_ID}/annul", {}),
    AccessCase(
        "PUT",
        f"/api/v1/notification/{UNKNOWN_ID}/status/ACKNOWLEDGED",
        {},
    ),
    AccessCase("POST", "/api/v1/application/possibility-check", {}),
    AccessCase("POST", "/api/v1/application/registration", {}),
)


def _assert_endpoint_is_authorized(response: Response) -> None:
    """Отделить проверку роли от бизнес-валидности переданных данных."""
    assert response.status_code not in (401, 403), (
        f"Роль не получила доступ к endpoint: {response.status_code} {response.text[:500]}"
    )
    assert response.status_code < 500, (
        f"Endpoint завершился серверной ошибкой: {response.status_code} {response.text[:500]}"
    )
    if response.status_code >= 400:
        assert "application/json" in response.headers.get("content-type", "")
        assert response.text.strip(), "Ошибка должна содержать диагностическое тело"


def _ensure_role_fixture_is_usable(
    http_client: HttpClient,
    headers: dict[str, str],
    role_name: str,
) -> None:
    """Пропустить матрицу, если стендовый токен не даёт открыть собственный профиль."""
    response = http_client.get("/api/v1/taxpayer", headers=headers)
    if response.status_code == 403:
        pytest.skip(
            f"Тестовые данные {role_name} не соответствуют роли: GET /taxpayer возвращает 403",
        )
    assert response.status_code == 200, (
        f"Не удалось подтвердить предусловие {role_name}: {response.status_code} {response.text[:500]}"
    )


@allure.feature("Role permissions")
@allure.story("Доступ ограниченных банковских ролей")
@pytest.mark.rest_api
@pytest.mark.smoke
@pytest.mark.parametrize("case", ALLOWED_ENDPOINTS, ids=lambda case: case.id)
@pytest.mark.parametrize(
    ("role_name", "headers_fixture"),
    [
        ("BOUND_BANK_CLIENT", "bound_bank_headers"),
        ("EX_BANK_CLIENT", "ex_bank_headers"),
    ],
)
def test_limited_bank_role_can_reach_allowed_endpoint(
    request: pytest.FixtureRequest,
    http_client: HttpClient,
    role_name: str,
    headers_fixture: str,
    case: AccessCase,
) -> None:
    """Разрешённый endpoint не отклоняет запрос на уровне авторизации."""
    headers: dict[str, str] = request.getfixturevalue(headers_fixture)
    _ensure_role_fixture_is_usable(http_client, headers, role_name)

    response = http_client.request(
        method=case.method,
        url=case.path,
        headers=headers,
        json=case.payload,
    )

    _assert_endpoint_is_authorized(response)
