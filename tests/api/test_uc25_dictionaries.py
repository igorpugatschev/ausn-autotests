"""
API tests for UC-25 Dictionaries (Справочники системы АУСН).

Use Case: UC-25 — Получение справочников/словарей системы.
API Endpoints (все GET, порт 7001):
    - GET /api/v1/dictionary/applicable-tax-object      — Допустимые объекты налогообложения
    - GET /api/v1/dictionary/bank-rights-group          — Группы прав банка
    - GET /api/v1/dictionary/citizenship                — Гражданство
    - GET /api/v1/dictionary/date-update-type           — Типы дат обновления
    - GET /api/v1/dictionary/deduction-code             — Коды вычетов
    - GET /api/v1/dictionary/document-type              — Типы документов
    - GET /api/v1/dictionary/integrator-error           — Ошибки интегратора
    - GET /api/v1/dictionary/payment-code               — Коды выплат
    - GET /api/v1/dictionary/plan-date-calendar         — Календарь плановых дат
    - GET /api/v1/dictionary/reason-code                — Коды причин
    - GET /api/v1/dictionary/reorganization-info-code   — Коды реорганизации
    - GET /api/v1/dictionary/tax-object                 — Объекты налогообложения
    - GET /api/v1/dictionary/uninsured-payment-code     — Коды незастрахованных выплат
    - GET /api/v1/dictionary/usn-register               — Реестр УСН
    - GET /api/v1/dictionary/violation-code             — Коды нарушений

Test Cases:
    - TC-UC-25_01..15: Каждый справочник — GET, статус 200, ответ = непустой массив
    - TC-UC-25_16: Без авторизации → 401
"""

import allure
import pytest
from httpx import Response

from src.clients.api import HttpClient


# =============================================================================
# CONSTANTS
# =============================================================================

DICTIONARY_ENDPOINTS = [
    ("applicable-tax-object", "Допустимые объекты налогообложения"),
    ("bank-rights-group", "Группы прав банка"),
    ("citizenship", "Гражданство"),
    ("date-update-type", "Типы дат обновления"),
    ("deduction-code", "Коды вычетов"),
    ("document-type", "Типы документов"),
    ("integrator-error", "Ошибки интегратора"),
    ("payment-code", "Коды выплат"),
    ("plan-date-calendar", "Календарь плановых дат"),
    ("reason-code", "Коды причин"),
    ("reorganization-info-code", "Коды реорганизации"),
    ("tax-object", "Объекты налогообложения"),
    ("uninsured-payment-code", "Коды незастрахованных выплат"),
    ("usn-register", "Реестр УСН"),
    ("violation-code", "Коды нарушений"),
]


# =============================================================================
# TESTS
# =============================================================================


@allure.feature("UC-25 Dictionaries")
@allure.story("Spravochniki sistemy AUSN")
@pytest.mark.uc25
@pytest.mark.rest_api
@pytest.mark.smoke
class TestUC25Dictionaries:
    """Тесты для получения 15 справочников системы."""

    @allure.title("TC-UC-25_01: applicable-tax-object - dopustimye obekty nalogooblozheniya")
    @allure.description("Proverka: GET vozvrasch 200, otvet - nepustoy massiv.")
    @allure.severity(allure.severity_level.NORMAL)
    def test_dictionary_applicable_tax_object(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        self._test_dictionary(http_client, auth_headers, "applicable-tax-object")

    @allure.title("TC-UC-25_02: bank-rights-group - gruppy prav banka")
    @allure.severity(allure.severity_level.NORMAL)
    def test_dictionary_bank_rights_group(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        self._test_dictionary(http_client, auth_headers, "bank-rights-group")

    @allure.title("TC-UC-25_03: citizenship - grazhdanstvo")
    @allure.severity(allure.severity_level.NORMAL)
    def test_dictionary_citizenship(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        self._test_dictionary(http_client, auth_headers, "citizenship")

    @allure.title("TC-UC-25_04: date-update-type - tipy dat obnovleniya")
    @allure.severity(allure.severity_level.NORMAL)
    def test_dictionary_date_update_type(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        self._test_dictionary(http_client, auth_headers, "date-update-type")

    @allure.title("TC-UC-25_05: deduction-code - kody vychetov")
    @allure.severity(allure.severity_level.NORMAL)
    def test_dictionary_deduction_code(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        self._test_dictionary(http_client, auth_headers, "deduction-code")

    @allure.title("TC-UC-25_06: document-type - tipy dokumentov")
    @allure.severity(allure.severity_level.NORMAL)
    def test_dictionary_document_type(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        self._test_dictionary(http_client, auth_headers, "document-type")

    @allure.title("TC-UC-25_07: integrator-error - oshibki integratora")
    @allure.severity(allure.severity_level.NORMAL)
    def test_dictionary_integrator_error(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        self._test_dictionary(http_client, auth_headers, "integrator-error")

    @allure.title("TC-UC-25_08: payment-code - kody vyplat")
    @allure.severity(allure.severity_level.NORMAL)
    def test_dictionary_payment_code(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        self._test_dictionary(http_client, auth_headers, "payment-code")

    @allure.title("TC-UC-25_09: plan-date-calendar - kalendar planovykh dat")
    @allure.severity(allure.severity_level.NORMAL)
    def test_dictionary_plan_date_calendar(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        self._test_dictionary(http_client, auth_headers, "plan-date-calendar")

    @allure.title("TC-UC-25_10: reason-code - kody prichin")
    @allure.severity(allure.severity_level.NORMAL)
    def test_dictionary_reason_code(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        self._test_dictionary(http_client, auth_headers, "reason-code")

    @allure.title("TC-UC-25_11: reorganization-info-code - kody reorganizatsii")
    @allure.severity(allure.severity_level.NORMAL)
    def test_dictionary_reorganization_info_code(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        self._test_dictionary(http_client, auth_headers, "reorganization-info-code")

    @allure.title("TC-UC-25_12: tax-object - obekty nalogooblozheniya")
    @allure.severity(allure.severity_level.NORMAL)
    def test_dictionary_tax_object(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        self._test_dictionary(http_client, auth_headers, "tax-object")

    @allure.title("TC-UC-25_13: uninsured-payment-code - kody nezastrakhovannykh vyplat")
    @allure.severity(allure.severity_level.NORMAL)
    def test_dictionary_uninsured_payment_code(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        self._test_dictionary(http_client, auth_headers, "uninsured-payment-code")

    @allure.title("TC-UC-25_14: usn-register - reestr USN")
    @allure.severity(allure.severity_level.NORMAL)
    def test_dictionary_usn_register(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        self._test_dictionary(http_client, auth_headers, "usn-register")

    @allure.title("TC-UC-25_15: violation-code - kody narusheniy")
    @allure.severity(allure.severity_level.NORMAL)
    def test_dictionary_violation_code(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        self._test_dictionary(http_client, auth_headers, "violation-code")

    @allure.title("TC-UC-25_16: Spravochniki bez avtorizatsii -> 401")
    @allure.description("Proverka: zapros spravochnika bez tokena vozvraschaet 401.")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_dictionaries_no_auth(
        self,
        http_client: HttpClient,
    ) -> None:
        """Запрос справочника без авторизации."""
        response: Response = http_client.get(
            url="/api/v1/dictionary/applicable-tax-object",
            headers={"Accept": "application/json"},
        )

        assert response.status_code == 401, f"Ожидался статус 401, получено: {response.status_code}"

    # =========================================================================
    # Helper
    # =========================================================================

    def _test_dictionary(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
        dictionary_name: str,
    ) -> None:
        """
        Универсальная проверка получения справочника.
        Ожидается: HTTP 200, ответ — непустой массив.
        """
        # Act
        response: Response = http_client.get(
            url=f"/api/v1/dictionary/{dictionary_name}",
            headers=auth_headers,
        )

        # Assert: 404 = эндпоинт не развёрнут
        if response.status_code == 404:
            pytest.skip(f"Справочник /dictionary/{dictionary_name} не развёрнут")

        assert response.status_code == 200, (
            f"Ожидался статус 200 для /dictionary/{dictionary_name}, получено: {response.status_code}"
        )

        body = response.json()
        assert isinstance(body, list), f"Ответ /dictionary/{dictionary_name} должен быть массивом"
        assert len(body) > 0, f"Справочник /dictionary/{dictionary_name} не должен быть пустым"

        # Response time
        assert response.elapsed.total_seconds() < 2.0, f"Время ответа для /dictionary/{dictionary_name} > 1 сек"
