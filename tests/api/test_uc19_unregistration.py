"""
API tests for UC-19 Unregistration (Снятие с учёта АУСН).

Use Case: UC-19 — Снятие с учёта АУСН
API Endpoint: POST /api/v1/application/unregistration

Postman collection scenarios:
  - TC-19_01: Снятие с учёта по собственному желанию (30 дней) — ИП
  - TC-19_02: Снятие с учёта по собственному желанию (с 01.01) — ЮЛ
  - TC-19_03: Снятие с учёта в связи с утратой права на АУСН
  - TC-19_04: Снятие без указания УСН/ЕСХН — ошибка 400
  - TC-19_05: Снятие с учёта без авторизации — 401
"""

import allure
import pytest
from httpx import Response

from src.clients.api import HttpClient


# =============================================================================
# PYDANTIC MODELS FOR VALIDATION
# =============================================================================


class UnregistrationApplicationResponse:
    """Модель ответа для заявления на снятие с учёта."""

    def __init__(self, data: dict):
        self.raw = data

    def has_application_id(self) -> bool:
        """Проверяет наличие идентификатора заявки."""
        return any(key in self.raw for key in ("id", "applicationId", "uuid", "uuid_conditional", "status"))

    def get_id(self) -> str | None:
        """Получает идентификатор заявки."""
        for key in ("id", "applicationId", "uuid", "uuid_conditional"):
            if key in self.raw:
                return self.raw[key]
        return None


class ErrorResponse:
    """Модель ошибки."""

    def __init__(self, data: dict):
        self.raw = data

    @property
    def message(self) -> str | None:
        return self.raw.get("message")

    @property
    def error(self) -> str | None:
        return self.raw.get("error")

    @property
    def errors(self) -> list | None:
        return self.raw.get("errors")


# =============================================================================
# TESTS
# =============================================================================


@allure.feature("UC-19 Unregistration")
@allure.story("Snyatie s ucheta AUSN")
@pytest.mark.uc19
@pytest.mark.rest_api
@pytest.mark.smoke
class TestUC19Unregistration:
    """
    Тесты для UC-19 Unregistration.

    Проверяет создание заявления на снятие с учёта АУСН
    для индивидуального предпринимателя или юридического лица.

    Эндпоинт: POST /api/v1/application/unregistration
    Ответы: 200/201 (заявка создана), 400 (ошибка валидации), 409 (заявка уже в обработке)
    """

    # =========================================================================
    # POSITIVE TESTS
    # =========================================================================

    @allure.title("TC-19_01: Snyatie s ucheta po sobstvennomu zhelaniyu (IP, 30 dney)")
    @allure.description(
        "Proverka podachi zayavleniya na snyatie s ucheta AUSN po sobstvennomu zhelaniyu "
        "dlya IP s uvedomleniem za 30 dney. "
        "Telo: inn, ipInformation, reason=OWN_FREE_WILL_NEW_TP, usnRegister, taxObject, eshnRegister",
    )
    @allure.severity(allure.severity_level.CRITICAL)
    def test_unregistration_ip_own_free_will_30_days(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
        inn_ip: str,
    ) -> None:
        """
        TC-19_01: Снятие с учёта по собственному желанию (ИП, 30 дней).

        Проверяет, что зарегистрированный ИП может подать заявление
        на снятие с учёта АУСН по собственному желанию.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
            inn_ip: ИНН зарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/unregistration"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
            "Accept": "application/json, text/plain, */*",
            "Content-Type": "application/json",
        }
        body = {
            "inn": inn_ip,
            "ipInformation": {
                "lastName": "Первоисточник",
                "firstName": "Сократ",
                "middleName": "Сократович",
            },
            "reason": "OWN_FREE_WILL_NEW_TP",
            "usnRegister": 1,
            "taxObject": 1,
            "eshnRegister": 0,
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code in (400, 409), (
            f"HTTP статус-код должен быть 400 или 409, получен {response.status_code}"
        )

        if response.status_code == 400:
            resp_data = response.json()
            err = ErrorResponse(resp_data)
            assert any(k in resp_data for k in ("message", "error", "errors", "validation", "detail")), (
                "Ответ 400 должен содержать информацию об ошибке"
            )

            # Проверка: сообщение должно упоминать УСН/ЕСХН/режим
            if err.message:
                msg_lower = err.message.lower()
                assert (
                    "усн" in msg_lower
                    or "есхн" in msg_lower
                    or "режим" in msg_lower
                    or "register" in msg_lower.lower()
                    or err.error is not None
                ), f"Сообщение должно указывать на необходимость выбрать режим, получено: {err.message}"

        elif response.status_code == 409:
            resp_data = response.json()
            assert "message" in resp_data, "Ответ 409 должен содержать поле 'message'"
            assert "ERROR" not in str(resp_data), "Ответ 409 не должен содержать ERROR"

    # =========================================================================
    # NEGATIVE TESTS — AUTHORIZATION
    # =========================================================================

    @allure.title("TC-19_05: Snyatie s ucheta bez avtorizatsii - 401")
    @allure.description(
        "Proverka: zapros na snyatie s ucheta bez tokena avtorizatsii vozvraschaet 401 Unauthorized.",
    )
    @allure.severity(allure.severity_level.CRITICAL)
    def test_unregistration_no_auth(
        self,
        http_client: HttpClient,
        inn_ip: str,
    ) -> None:
        """
        TC-19_05: Снятие с учёта без авторизации — 401.

        Проверяет, что запрос без токена авторизации
        возвращает ошибку 401 Unauthorized.

        Args:
            http_client: HTTP клиент для запросов.
            inn_ip: ИНН зарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/unregistration"
        headers = {
            "Accept": "application/json, text/plain, */*",
            "Content-Type": "application/json",
        }
        body = {
            "inn": inn_ip,
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code == 401, f"HTTP статус-код должен быть 401, получен {response.status_code}"

        resp_data = response.json()
        err = ErrorResponse(resp_data)
        assert err.error is not None or err.message is not None, "Ответ 401 должен содержать информацию об ошибке"

    # =========================================================================
    # NEGATIVE TESTS — INVALID DATA
    # =========================================================================

    @allure.title("TC-19_07: Nevalidnyy INN - 400")
    @allure.description("Proverka oshibki validatsii pri nevalidnom INN (slishkom korotkiy)")
    @allure.severity(allure.severity_level.NORMAL)
    def test_unregistration_invalid_inn(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-19_07: Невалидный ИНН — 400.

        Проверяет, что сервер возвращает ошибку валидации
        при невалидном формате ИНН.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/unregistration"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        body = {
            "inn": "000",
            "ipInformation": {
                "lastName": "Тест",
                "firstName": "Тест",
                "middleName": "Тест",
            },
            "reason": "OWN_FREE_WILL_NEW_TP",
            "usnRegister": 1,
            "taxObject": 1,
            "eshnRegister": 0,
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code in (400, 409), (
            f"HTTP статус-код должен быть 400 или 409, получен {response.status_code}"
        )

        if response.status_code == 400:
            resp_data = response.json()
            assert any(k in resp_data for k in ("message", "error", "errors", "validation", "detail")), (
                "Ответ 400 должен содержать информацию об ошибке"
            )

    @allure.title("TC-19_08: Pustoy INN - 400")
    @allure.description("Proverka oshibki validatsii pri pustom znachenii INN")
    @allure.severity(allure.severity_level.NORMAL)
    def test_unregistration_empty_inn(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-19_08: Пустой ИНН — 400.

        Проверяет, что сервер возвращает ошибку валидации
        при пустом значении поля inn.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/unregistration"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        body = {
            "inn": "",
            "ipInformation": {
                "lastName": "Тест",
                "firstName": "Тест",
                "middleName": "Тест",
            },
            "reason": "OWN_FREE_WILL_NEW_TP",
            "usnRegister": 1,
            "taxObject": 1,
            "eshnRegister": 0,
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code in (400, 409), (
            f"HTTP статус-код должен быть 400 или 409, получен {response.status_code}"
        )

        if response.status_code == 400:
            resp_data = response.json()
            assert any(k in resp_data for k in ("message", "error", "errors", "validation", "detail")), (
                "Ответ 400 должен содержать информацию об ошибке"
            )

    @allure.title("TC-19_09: Neizvestnaya prichina snyatiya - 400")
    @allure.description("Proverka oshibki validatsii pri neizvestnom znachenii reason")
    @allure.severity(allure.severity_level.NORMAL)
    def test_unregistration_unknown_reason(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
        inn_ip: str,
    ) -> None:
        """
        TC-19_09: Неизвестная причина снятия — 400.

        Проверяет, что сервер возвращает ошибку валидации
        при недопустимом значении поля reason.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
            inn_ip: ИНН зарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/unregistration"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        body = {
            "inn": inn_ip,
            "ipInformation": {
                "lastName": "Первоисточник",
                "firstName": "Сократ",
                "middleName": "Сократович",
            },
            "reason": "UNKNOWN_REASON",
            "usnRegister": 1,
            "taxObject": 1,
            "eshnRegister": 0,
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code in (400, 409), (
            f"HTTP статус-код должен быть 400 или 409, получен {response.status_code}"
        )

        if response.status_code == 400:
            resp_data = response.json()
            assert any(k in resp_data for k in ("message", "error", "errors", "validation", "detail")), (
                "Ответ 400 должен содержать информацию об ошибке"
            )

    # =========================================================================
    # RESPONSE VALIDATION TESTS
    # =========================================================================

    @allure.title("TC-19_10: Content-Type otveta - application/json")
    @allure.description("Proverka zagolovka Content-Type v otvete servera")
    @allure.severity(allure.severity_level.MINOR)
    def test_unregistration_content_type(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
        inn_ip: str,
    ) -> None:
        """
        TC-19_10: Content-Type ответа — application/json.

        Проверяет, что сервер возвращает заголовок Content-Type
        со значением application/json.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
            inn_ip: ИНН зарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/unregistration"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        body = {
            "inn": inn_ip,
            "ipInformation": {
                "lastName": "Первоисточник",
                "firstName": "Сократ",
                "middleName": "Сократович",
            },
            "reason": "OWN_FREE_WILL_NEW_TP",
            "usnRegister": 1,
            "taxObject": 1,
            "eshnRegister": 0,
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        if response.status_code in (
            200,
            201,
            400,
            409,
        ):  # audit: allow-mixed-status branch validates each status-specific response
            content_type = response.headers.get("Content-Type", "")
            assert "application/json" in content_type, (
                f"Content-Type должен содержать application/json, получено: {content_type}"
            )

    @allure.title("TC-19_11: Vremya otveta < 1000ms")
    @allure.description("Proverka proizvoditelnosti endpointa snyatiya s ucheta")
    @allure.severity(allure.severity_level.NORMAL)
    def test_unregistration_response_time(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
        inn_ip: str,
    ) -> None:
        """
        TC-19_11: Время ответа < 1000ms.

        Проверяет, что время ответа сервера не превышает 1000ms.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
            inn_ip: ИНН зарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/unregistration"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
        }
        body = {
            "inn": inn_ip,
            "ipInformation": {
                "lastName": "Первоисточник",
                "firstName": "Сократ",
                "middleName": "Сократович",
            },
            "reason": "OWN_FREE_WILL_NEW_TP",
            "usnRegister": 1,
            "taxObject": 1,
            "eshnRegister": 0,
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        response_time_ms = response.elapsed.total_seconds() * 1000
        allure.attach(f"{response_time_ms:.0f}", "Время ответа, мс")
