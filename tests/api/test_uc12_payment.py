"""Негативные API-проверки удалённых маршрутов платежей ЕНС и ОСС."""

from typing import Any

import allure
import pytest

from src.clients.api import HttpClient


REMOVED_PAYMENT_ROUTES: tuple[tuple[str, str, dict[str, Any] | None], ...] = (
    ("POST", "/api/v1/accrual/ens", {"amount": 10000.0, "paymentDate": "2026-04-13"}),
    (
        "POST",
        "/api/v1/accrual/oss",
        {
            "amount": 5000.0,
            "paymentDate": "2026-04-13",
            "ossChargeId": "00000000-0000-0000-0000-000000000000",
        },
    ),
    ("GET", "/api/v1/accrual/ens/requisites", None),
    ("GET", "/api/v1/accrual/oss/requisites", None),
)


@allure.feature("Payments")
@allure.story("Удалённые маршруты платежей")
@pytest.mark.uc12
@pytest.mark.rest_api
@pytest.mark.smoke
@pytest.mark.parametrize(
    ("method", "path", "payload"),
    REMOVED_PAYMENT_ROUTES,
    ids=("ens-payment", "oss-payment", "ens-requisites", "oss-requisites"),
)
def test_removed_payment_route_returns_not_found_or_method_not_allowed(
    http_client: HttpClient,
    auth_headers: dict[str, str],
    method: str,
    path: str,
    payload: dict[str, Any] | None,
) -> None:
    """Удалённый либо неподдерживаемый маршрут отвечает 404/405, но не 5xx."""
    response = http_client.request(
        method=method,
        url=path,
        headers={**auth_headers, "Content-Type": "application/json"},
        json=payload,
    )

    assert response.status_code in (404, 405), (
        f"{method} {path}: ожидался 404/405, получен {response.status_code}: {response.text[:500]}"
    )
    assert response.status_code < 500


@allure.feature("Payments")
@allure.story("Авторизация удалённых маршрутов")
@pytest.mark.uc12
@pytest.mark.rest_api
@pytest.mark.smoke
def test_removed_payment_route_without_authentication_is_rejected(
    http_client: HttpClient,
) -> None:
    """Защитный фильтр отклоняет запрос без токена до маршрутизации."""
    response = http_client.post(
        url="/api/v1/accrual/ens",
        headers={"Accept": "application/json", "Content-Type": "application/json"},
        json={"amount": 10000.0, "paymentDate": "2026-04-13"},
    )

    assert response.status_code == 401, response.text
