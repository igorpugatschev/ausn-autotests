"""
API tests for UC-20 Tax Regime Change (Смена объекта налогообложения).

Use Case: UC-20 — Смена объекта налогообложения
API Endpoints:
    - POST /api/v1/application/change-tax-regime  — Заявка на смену налогового режима

Test Cases:
    - TC-20_01: Смена объекта (INCOME → INCOME_MINUS_EXPENSES) — NEXT_YEAR
    - TC-20_02: Смена объекта (INCOME_MINUS_EXPENSES → INCOME) — NEXT_YEAR
    - TC-20_03: Смена объекта для ИП < 30 дней (IMMEDIATELY)
    - TC-20_04: Невалидный taxObject — ошибка валидации 400
    - TC-20_05: Невалидный dateUpdateType — ошибка валидации 400
    - TC-20_06: Смена объекта без авторизации — 401
"""

import allure
import pytest
from httpx import Response
from pydantic import BaseModel

from src.clients.api import HttpClient


def _assert_application_created_or_skip_processing(response: Response) -> None:
    if response.status_code == 409:
        pytest.skip("Для тестового INN уже обрабатывается заявление этого типа")
    assert response.status_code in (200, 201), (
        f"Ожидался статус 200/201, получено: {response.status_code}: {response.text[:500]}"
    )


# =============================================================================
# PYDANTIC MODELS FOR VALIDATION
# =============================================================================


class TaxRegimeChangeResponse(BaseModel):
    """Модель ответа для заявки на смену налогового режима."""

    id: str | None = None
    uuid: str | None = None
    status: str | None = None
    type: str | None = None


class ErrorResponse(BaseModel):
    """Модель ошибки."""

    error: str | None = None
    message: str | None = None
    details: list | None = None


# =============================================================================
# TESTS
# =============================================================================


@allure.feature("UC-20 Tax Regime Change")
@allure.story("Smena nalogovogo rezhima")
@pytest.mark.uc20
@pytest.mark.rest_api
@pytest.mark.smoke
class TestUC20TaxRegimeChangePositive:
    """Позитивные тесты для смены объекта налогообложения."""

    @allure.title("TC-20_01: Smena obekta (INCOME -> INCOME_MINUS_EXPENSES) - NEXT_YEAR")
    @allure.description(
        "Proverka uspeshnoy zayavki na smenu nalogovogo rezhima s INCOME na INCOME_MINUS_EXPENSES "
        "s datoy obnovleniya NEXT_YEAR.",
    )
    @allure.severity(allure.severity_level.CRITICAL)
    def test_change_tax_regime_income_to_expenses(
        self,
        http_client: HttpClient,
        auth_token_registered_ip: str,
        inn_registered_ip: str,
    ) -> None:
        """
        TC-20_01: Смена объекта (INCOME → INCOME_MINUS_EXPENSES) — NEXT_YEAR.
        """
        # Arrange
        headers = {
            "Accept": "application/json",
            "Authorization": auth_token_registered_ip,
            "Content-Type": "application/json",
        }
        payload = {
            "inn": inn_registered_ip,
            "updateRequestDate": "2026-03-23T10:00:00Z",
            "taxObject": "INCOME_MINUS_EXPENSES",
            "dateUpdateType": "NEXT_YEAR",
        }

        # Act
        response: Response = http_client.post(
            url="/api/v1/application/change-tax-regime",
            headers=headers,
            json=payload,
        )

        # Assert
        _assert_application_created_or_skip_processing(response)

        try:
            body = response.json()
        except Exception:
            body = response.text
        if isinstance(body, dict):
            assert any(key in body for key in ("uuid", "id", "status")), (
                f"Ответ должен содержать uuid/id/status, получено: {list(body.keys())}"
            )
        else:
            assert body, "Ответ не должен быть пустым"

        # Response time
        allure.attach(str(response.elapsed.total_seconds()), "Время ответа, сек")

    @allure.title("TC-20_02: Smena obekta (INCOME_MINUS_EXPENSES -> INCOME) - NEXT_YEAR")
    @allure.description(
        "Proverka uspeshnoy zayavki na smenu nalogovogo rezhima s INCOME_MINUS_EXPENSES na INCOME "
        "dlya yuridicheskogo litsa s datoy obnovleniya NEXT_YEAR.",
    )
    @allure.severity(allure.severity_level.CRITICAL)
    def test_change_tax_regime_expenses_to_income(
        self,
        http_client: HttpClient,
        auth_token_registered_ul: str,
        inn_registered_ul: str,
        kpp_ul: str,
    ) -> None:
        """
        TC-20_02: Смена объекта (INCOME_MINUS_EXPENSES → INCOME) — NEXT_YEAR.
        """
        # Arrange
        headers = {
            "Accept": "application/json",
            "Authorization": auth_token_registered_ul,
            "Content-Type": "application/json",
        }
        payload = {
            "inn": inn_registered_ul,
            "updateRequestDate": "2026-03-23T10:00:00Z",
            "taxObject": "INCOME",
            "dateUpdateType": "NEXT_YEAR",
        }

        # Act
        response: Response = http_client.post(
            url="/api/v1/application/change-tax-regime",
            headers=headers,
            json=payload,
        )

        # Assert
        _assert_application_created_or_skip_processing(response)

        try:
            body = response.json()
        except Exception:
            body = response.text
        if isinstance(body, dict):
            assert any(key in body for key in ("uuid", "id", "status")), (
                f"Ответ должен содержать uuid/id/status, получено: {list(body.keys())}"
            )
        else:
            assert body, "Ответ не должен быть пустым"

        allure.attach(str(response.elapsed.total_seconds()), "Время ответа, сек")

    @allure.title("TC-20_03: Smena obekta dlya IP < 30 dney (IMMEDIATELY)")
    @allure.description(
        "Proverka zayavki na smenu rezhima dlya IP, zaregistrirovannogo menee 30 dney nazad. "
        "Tip obnovleniya: IMMEDIATELY (nemedlenno).",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_change_tax_regime_immediately(
        self,
        http_client: HttpClient,
        auth_token_registered_ip: str,
        inn_registered_ip: str,
    ) -> None:
        """
        TC-20_03: Смена объекта для ИП < 30 дней (IMMEDIATELY).
        """
        # Arrange
        headers = {
            "Accept": "application/json",
            "Authorization": auth_token_registered_ip,
            "Content-Type": "application/json",
        }
        payload = {
            "inn": inn_registered_ip,
            "updateRequestDate": "2026-03-23T10:00:00Z",
            "taxObject": "INCOME_MINUS_EXPENSES",
            "dateUpdateType": "IMMEDIATELY",
        }

        # Act
        response: Response = http_client.post(
            url="/api/v1/application/change-tax-regime",
            headers=headers,
            json=payload,
        )

        # Assert
        _assert_application_created_or_skip_processing(response)

        allure.attach(str(response.elapsed.total_seconds()), "Время ответа, сек")


@allure.feature("UC-20 Tax Regime Change")
@allure.story("Validatsiya i negativnye stsenarii")
@pytest.mark.uc20
@pytest.mark.rest_api
class TestUC20TaxRegimeChangeNegative:
    """Негативные тесты для смены объекта налогообложения."""

    @allure.title("TC-20_04: Nevalidnyy taxObject - oshibka validatsii 400")
    @allure.description(
        "Proverka: zapros s nevalidnym znacheniem taxObject vozvraschaet 400 VALIDATION_ERROR.",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_invalid_tax_object(
        self,
        http_client: HttpClient,
        auth_token_registered_ip: str,
        inn_registered_ip: str,
    ) -> None:
        """
        TC-20_04: Невалидный taxObject — ошибка валидации 400.
        """
        # Arrange
        headers = {
            "Accept": "application/json",
            "Authorization": auth_token_registered_ip,
            "Content-Type": "application/json",
        }
        payload = {
            "inn": inn_registered_ip,
            "updateRequestDate": "2026-03-23T10:00:00Z",
            "taxObject": "INVALID_VALUE",
            "dateUpdateType": "NEXT_YEAR",
        }

        # Act
        response: Response = http_client.post(
            url="/api/v1/application/change-tax-regime",
            headers=headers,
            json=payload,
        )

        # Assert
        if response.status_code == 400:
            body = response.json()
            assert any(key in body for key in ("error", "message", "validation")), (
                f"400 ответ должен содержать error/message/validation, получено: {list(body.keys())}"
            )
            if "error" in body:
                assert body["error"] == "VALIDATION_ERROR", (
                    f"Ожидался error='VALIDATION_ERROR', получено: {body['error']}"
                )
            if "details" in body:
                assert isinstance(body["details"], list), "details должен быть массивом"
        else:
            pytest.fail(
                f"Ожидался статус 400, получено: {response.status_code}",
            )

    @allure.title("TC-20_05: Nevalidnyy dateUpdateType - oshibka validatsii 400")
    @allure.description(
        "Proverka: zapros s nevalidnym znacheniem dateUpdateType vozvraschaet 400 VALIDATION_ERROR.",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_invalid_date_update_type(
        self,
        http_client: HttpClient,
        auth_token_registered_ip: str,
        inn_registered_ip: str,
    ) -> None:
        """
        TC-20_05: Невалидный dateUpdateType — ошибка валидации 400.
        """
        # Arrange
        headers = {
            "Accept": "application/json",
            "Authorization": auth_token_registered_ip,
            "Content-Type": "application/json",
        }
        payload = {
            "inn": inn_registered_ip,
            "updateRequestDate": "2026-03-23T10:00:00Z",
            "taxObject": "INCOME",
            "dateUpdateType": "INVALID_TYPE",
        }

        # Act
        response: Response = http_client.post(
            url="/api/v1/application/change-tax-regime",
            headers=headers,
            json=payload,
        )

        # Assert
        if response.status_code == 400:
            body = response.json()
            assert any(key in body for key in ("error", "message", "validation")), (
                f"400 ответ должен содержать error/message/validation, получено: {list(body.keys())}"
            )
            if "error" in body:
                assert body["error"] == "VALIDATION_ERROR"
            if "details" in body:
                assert isinstance(body["details"], list)
        else:
            pytest.fail(
                f"Ожидался статус 400, получено: {response.status_code}",
            )

    @allure.title("TC-20_06: Smena obekta bez avtorizatsii - 401")
    @allure.description(
        "Proverka: zapros na smenu nalogovogo rezhima bez tokena avtorizatsii vozvraschaet 401.",
    )
    @allure.severity(allure.severity_level.CRITICAL)
    def test_change_tax_regime_no_auth(
        self,
        http_client: HttpClient,
    ) -> None:
        """
        TC-20_06: Смена объекта без авторизации — 401.
        """
        # Arrange
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        payload = {"inn": "900000000031"}

        # Act
        response: Response = http_client.post(
            url="/api/v1/application/change-tax-regime",
            headers=headers,
            json=payload,
        )

        # Assert
        assert response.status_code == 401, f"Ожидался статус 401, получено: {response.status_code}"

        body = response.json()
        assert any(key in body for key in ("error", "message")), (
            f"401 ответ должен содержать error/message, получено: {list(body.keys())}"
        )
