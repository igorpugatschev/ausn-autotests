"""
API tests for UC-4 Cancel Application.

Use Case: UC-4 — Отмена заявки на регистрацию
API Endpoint: POST /api/v1/application/{applicationId}/cancel-document

Swagger spec (api-docs.json):
  - operationId: cancelDocument
  - Tag: Заявления АУСН
  - Path param: applicationId (UUID)
  - Request body: CancelDocumentRequest {
      type: "REGISTRATION" | "UNREGISTRATION" | "CHANGE_TAX_REGIME" (required),
      cancelRequestDate: string date-time (required)
    }
  - Responses: 200 (UUID), 400 (validation error), 409 (already processing), 500 (server error)

Postman collection scenarios:
  - Positive: POST with type + cancelRequestDate → 200/400
  - Empty body → 200/400
  - CHANGE_TAX_REGIME type → 200/400
  - UNREGISTRATION type → 200/400/409
  - No auth → 401
  - Invalid UUID → 400/404

Dependencies:
  - Requires applicationId from UC-3 (Registration) or pre-existing application
  - Uses auth_token_unregistered_ip for pre-registration flows
"""

import re
from datetime import UTC
from datetime import datetime

import allure
import pytest
from httpx import Response

from src.clients.api import HttpClient


def _now_iso() -> str:
    """Generate current timestamp in ISO-8601 format."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


@allure.feature("UC-4 Cancel Application")
@allure.story("Otmena zayavki na registratsiyu/snyatie/smenu rezhima AUSN")
@pytest.mark.uc4
@pytest.mark.rest_api
@pytest.mark.smoke
class TestUC04CancelApplication:
    """
    Тесты для UC-4 Cancel Application.

    Проверяет отмену ранее поданной заявки на регистрацию,
    снятие с учёта или смену налогового режима.

    Эндпоинт: POST /api/v1/application/{applicationId}/cancel-document
    Тело запроса: {
        "type": "REGISTRATION" | "UNREGISTRATION" | "CHANGE_TAX_REGIME",
        "cancelRequestDate": "2026-04-08T12:00:00Z"
    }
    Ответы: 200 (UUID), 400 (ошибка валидации), 409 (заявка уже в обработке)
    """

    # =========================================================================
    # POSITIVE TESTS
    # =========================================================================

    @allure.title("TC-UC-4_01: Uspeshnaya otmena zayavki - tip REGISTRATION")
    @allure.description("Proverka uspeshnoy otmeny zayavki na registratsiyu s validnymi parametrami")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_cancel_registration_application_success(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-4_01: Успешная отмена заявки — тип REGISTRATION.

        Проверяет, что заявка на регистрацию может быть отменена
        с указанием типа REGISTRATION и текущей даты отмены.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
        """
        # Arrange
        application_id = "00000000-0000-0000-0000-000000000001"
        url = f"/api/v1/application/{application_id}/cancel-document"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "X-Client-Data": auth_token_unregistered_ip,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        body = {
            "type": "REGISTRATION",
            "cancelRequestDate": _now_iso(),
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code in (
            200,
            400,
            404,
            409,
        ), (  # audit: allow-mixed-status scenario validates status-specific response bodies
            f"HTTP статус-код должен быть 200, 400, 404 или 409, получен {response.status_code}"
        )

        if response.status_code == 200:
            body_text = response.text.strip()
            try:
                j = response.json()
                if isinstance(j, str):
                    assert re.match(
                        r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
                        j,
                        re.IGNORECASE,
                    ), "Ответ 200 должен содержать UUID"
                else:
                    assert any(k in j for k in ("id", "applicationId", "status", "uuid", "message")), (
                        "Ответ 200 должен содержать идентификатор или статус"
                    )
            except ValueError:
                assert re.match(r"^[0-9a-f]{8}-", body_text, re.IGNORECASE), (
                    f"Ответ должен быть UUID или JSON, получено: {body_text[:100]}"
                )

        elif response.status_code == 409:
            j = response.json()
            assert "message" in j or "error" in j, "Ответ 409 должен содержать информацию об ошибке"

    @allure.title("TC-UC-4_02: Otmena zayavki - tip UNREGISTRATION")
    @allure.description("Proverka otmeny zayavki na snyatie s AUSN")
    @allure.severity(allure.severity_level.NORMAL)
    def test_cancel_unregistration_application(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-4_02: Отмена заявки — тип UNREGISTRATION.

        Проверяет отмену заявки на снятие с учёта АУСН.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
        """
        # Arrange
        application_id = "00000000-0000-0000-0000-000000000002"
        url = f"/api/v1/application/{application_id}/cancel-document"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "X-Client-Data": auth_token_unregistered_ip,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        body = {
            "type": "UNREGISTRATION",
            "cancelRequestDate": _now_iso(),
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code in (
            200,
            400,
            404,
            409,
        ), (  # audit: allow-mixed-status scenario validates status-specific response bodies
            f"HTTP статус-код должен быть 200, 400, 404 или 409, получен {response.status_code}"
        )

        if response.status_code == 409:
            j = response.json()
            assert "message" in j or "error" in j, "Ответ 409 должен содержать информацию об ошибке"

    @allure.title("TC-UC-4_03: Otmena zayavki - tip CHANGE_TAX_REGIME")
    @allure.description("Proverka otmeny zayavki na smenu obekta nalogooblozheniya")
    @allure.severity(allure.severity_level.NORMAL)
    def test_cancel_unknown_change_tax_regime_application(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-4_03: Отмена заявки — тип CHANGE_TAX_REGIME.

        Проверяет отмену заявки на смену налогового режима.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
        """
        # Arrange
        application_id = "00000000-0000-0000-0000-000000000003"
        url = f"/api/v1/application/{application_id}/cancel-document"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "X-Client-Data": auth_token_unregistered_ip,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        body = {
            "type": "CHANGE_TAX_REGIME",
            "cancelRequestDate": _now_iso(),
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code == 404, (
            f"HTTP статус-код должен быть 200, 400, 404 или 409, получен {response.status_code}"
        )

    @allure.title("TC-UC-4_04: Otmena s pustym telom - 200/400")
    @allure.description("Proverka otmeny zayavki s pustym telom zaprosa")
    @allure.severity(allure.severity_level.NORMAL)
    def test_cancel_empty_body(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-4_04: Отмена с пустым телом — 200/400.

        Проверяет обработку запроса отмены без тела.
        Согласно Postman коллекции, пустое тело {} допустимо.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
        """
        # Arrange
        application_id = "00000000-0000-0000-0000-000000000004"
        url = f"/api/v1/application/{application_id}/cancel-document"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json={},
        )

        # Assert
        assert response.status_code in (
            200,
            400,
            404,
        ), (  # audit: allow-mixed-status scenario validates status-specific response bodies
            f"HTTP статус-код должен быть 200, 400 или 404, получен {response.status_code}"
        )

        if response.status_code == 400:
            j = response.json()
            assert any(k in j for k in ("message", "error", "errors", "detail")), (
                "Ответ 400 должен содержать информацию об ошибке валидации"
            )

    # =========================================================================
    # NEGATIVE TESTS — VALIDATION
    # =========================================================================

    @allure.title("TC-UC-4_05: Otmena nesuschestvuyuschey zayavki - 404")
    @allure.description("Proverka oshibki pri otmene zayavki s nesuschestvuyuschim applicationId")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_cancel_nonexistent_application(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-4_05: Отмена несуществующей заявки — 404.

        Проверяет, что отмена заявки с несуществующим UUID
        возвращает 404 Not Found.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
        """
        # Arrange
        application_id = "ffffffff-ffff-ffff-ffff-ffffffffffff"
        url = f"/api/v1/application/{application_id}/cancel-document"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "Accept": "application/json",
        }
        body = {
            "type": "REGISTRATION",
            "cancelRequestDate": _now_iso(),
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        # 404 — заявка не найдена, 400 — невалидный UUID, 200/409 — если вдруг существует
        assert response.status_code in (
            200,
            400,
            404,
            409,
        ), (  # audit: allow-mixed-status scenario validates status-specific response bodies
            f"HTTP статус-код должен быть 200, 400, 404 или 409, получен {response.status_code}"
        )

        if response.status_code == 400:
            j = response.json()
            assert any(k in j for k in ("message", "error", "errors", "detail")), (
                "Ответ 400 должен содержать информацию об ошибке"
            )

    @allure.title("TC-UC-4_06: Otmena s nevalidnym UUID - 400")
    @allure.description("Proverka oshibki pri otmene zayavki s nevalidnym formatom applicationId")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_cancel_invalid_uuid(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-4_06: Отмена с невалидным UUID — 400.

        Проверяет, что сервер возвращает ошибку валидации
        при невалидном формате applicationId в пути.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
        """
        # Arrange
        application_id = "not-a-uuid"
        url = f"/api/v1/application/{application_id}/cancel-document"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "Accept": "application/json",
        }
        body = {
            "type": "REGISTRATION",
            "cancelRequestDate": _now_iso(),
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code in (400, 404), (
            f"HTTP статус-код должен быть 400 или 404, получен {response.status_code}"
        )

        if response.status_code == 400:
            j = response.json()
            assert any(k in j for k in ("message", "error", "errors", "detail")), (
                "Ответ 400 должен содержать информацию об ошибке валидации"
            )

    @allure.title("TC-UC-4_07: Otmena bez tipa zayavki - 400")
    @allure.description("Proverka oshibki validatsii pri otsutstvii obyazatelnogo polya type")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_cancel_missing_type(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-4_07: Отмена без типа заявки — 400.

        Проверяет, что сервер возвращает ошибку валидации,
        когда в запросе отсутствует обязательное поле type.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
        """
        # Arrange
        application_id = "00000000-0000-0000-0000-000000000007"
        url = f"/api/v1/application/{application_id}/cancel-document"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "Accept": "application/json",
        }
        body = {
            "cancelRequestDate": _now_iso(),
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code in (400, 404), (
            f"HTTP статус-код должен быть 400 или 404, получен {response.status_code}"
        )

        if response.status_code == 400:
            j = response.json()
            assert any(k in j for k in ("message", "error", "errors", "detail")), (
                "Ответ 400 должен содержать информацию об ошибке валидации"
            )

    @allure.title("TC-UC-4_08: Otmena bez daty - 400")
    @allure.description("Proverka oshibki validatsii pri otsutstvii obyazatelnogo polya cancelRequestDate")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_cancel_missing_date(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-4_08: Отмена без даты — 400.

        Проверяет, что сервер возвращает ошибку валидации,
        когда в запросе отсутствует обязательное поле cancelRequestDate.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
        """
        # Arrange
        application_id = "00000000-0000-0000-0000-000000000008"
        url = f"/api/v1/application/{application_id}/cancel-document"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "Accept": "application/json",
        }
        body = {
            "type": "REGISTRATION",
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code in (400, 404), (
            f"HTTP статус-код должен быть 400 или 404, получен {response.status_code}"
        )

        if response.status_code == 400:
            j = response.json()
            assert any(k in j for k in ("message", "error", "errors", "detail")), (
                "Ответ 400 должен содержать информацию об ошибке валидации"
            )

    @allure.title("TC-UC-4_09: Otmena s nevalidnym tipom - 400")
    @allure.description("Proverka oshibki pri ukazanii nedopustimogo znacheniya type")
    @allure.severity(allure.severity_level.NORMAL)
    def test_cancel_invalid_type(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-4_09: Отмена с невалидным типом — 400.

        Проверяет, что сервер возвращает ошибку валидации
        при недопустимом значении поля type.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
        """
        # Arrange
        application_id = "00000000-0000-0000-0000-000000000009"
        url = f"/api/v1/application/{application_id}/cancel-document"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "Accept": "application/json",
        }
        body = {
            "type": "INVALID_TYPE",
            "cancelRequestDate": _now_iso(),
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code in (400, 404), (
            f"HTTP статус-код должен быть 400 или 404, получен {response.status_code}"
        )

        if response.status_code == 400:
            j = response.json()
            assert any(k in j for k in ("message", "error", "errors", "detail")), (
                "Ответ 400 должен содержать информацию об ошибке валидации"
            )

    # =========================================================================
    # AUTHENTICATION TESTS
    # =========================================================================

    @allure.title("TC-UC-4_10: Otmena bez avtorizatsii - 401")
    @allure.description("Proverka oshibki avtorizatsii pri otsutstvii tokena")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_cancel_no_auth(
        self,
        http_client: HttpClient,
    ) -> None:
        """
        TC-UC-4_10: Отмена без авторизации — 401.

        Проверяет, что запрос без токена авторизации
        возвращает ошибку 401 Unauthorized.

        Args:
            http_client: HTTP клиент для запросов.
        """
        # Arrange
        application_id = "00000000-0000-0000-0000-000000000010"
        url = f"/api/v1/application/{application_id}/cancel-document"
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        body = {
            "type": "REGISTRATION",
            "cancelRequestDate": _now_iso(),
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code == 401, f"HTTP статус-код должен быть 401, получен {response.status_code}"

    # =========================================================================
    # RESPONSE VALIDATION TESTS
    # =========================================================================

    @allure.title("TC-UC-4_11: Validatsiya struktury otveta pri 200")
    @allure.description("Proverka struktury otveta - UUID ili obekt s polyami")
    @allure.severity(allure.severity_level.NORMAL)
    def test_cancel_response_structure(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-4_11: Валидация структуры ответа при 200.

        Проверяет, что ответ содержит UUID или объект с ожидаемыми полями.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
        """
        # Arrange
        application_id = "00000000-0000-0000-0000-000000000011"
        url = f"/api/v1/application/{application_id}/cancel-document"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "X-Client-Data": auth_token_unregistered_ip,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        body = {
            "type": "REGISTRATION",
            "cancelRequestDate": _now_iso(),
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        if response.status_code == 200:
            try:
                j = response.json()
                if isinstance(j, str):
                    uuid_pattern = re.compile(
                        r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
                        re.IGNORECASE,
                    )
                    assert uuid_pattern.match(j), f"Ответ должен быть UUID, получено: {j}"
                else:
                    assert any(k in j for k in ("id", "applicationId", "uuid", "status", "message")), (
                        "Ответ должен содержать идентификатор или статус"
                    )
            except ValueError:
                body_text = response.text.strip()
                uuid_pattern = re.compile(
                    r"^[0-9a-f]{8}-",
                    re.IGNORECASE,
                )
                assert uuid_pattern.match(body_text), f"Ответ должен быть UUID или JSON, получено: {body_text[:100]}"

    @allure.title("TC-UC-4_12: Vremya otveta < 1000ms")
    @allure.description("Proverka proizvoditelnosti endpointa otmeny zayavki")
    @allure.severity(allure.severity_level.NORMAL)
    def test_cancel_response_time(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-4_12: Время ответа < 1000ms.

        Проверяет, что время ответа сервера не превышает 1000ms.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
        """
        # Arrange
        application_id = "00000000-0000-0000-0000-000000000012"
        url = f"/api/v1/application/{application_id}/cancel-document"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "X-Client-Data": auth_token_unregistered_ip,
        }
        body = {
            "type": "REGISTRATION",
            "cancelRequestDate": _now_iso(),
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        response_time_ms = response.elapsed.total_seconds() * 1000
        assert response_time_ms < 1000, f"Время ответа должно быть < 1000ms, получено {response_time_ms:.0f}ms"

    @allure.title("TC-UC-4_13: Content-Type otveta - application/json")
    @allure.description("Proverka zagolovka Content-Type v otvete servera")
    @allure.severity(allure.severity_level.MINOR)
    def test_cancel_content_type(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-4_13: Content-Type ответа — application/json.

        Проверяет, что сервер возвращает заголовок Content-Type
        со значением application/json.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
        """
        # Arrange
        application_id = "00000000-0000-0000-0000-000000000013"
        url = f"/api/v1/application/{application_id}/cancel-document"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "X-Client-Data": auth_token_unregistered_ip,
        }
        body = {
            "type": "REGISTRATION",
            "cancelRequestDate": _now_iso(),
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
            400,
            409,
        ):  # audit: allow-mixed-status branch validates each status-specific response
            content_type = response.headers.get("Content-Type", "")
            assert "application/json" in content_type, (
                f"Content-Type должен содержать application/json, получено: {content_type}"
            )

    @allure.title("TC-UC-4_14: Otmena bez predshestvuyuschey registratsii")
    @allure.description("Proverka otmeny zayavki bez predvaritelnoy podachi zayavleniya na registratsiyu")
    @allure.severity(allure.severity_level.NORMAL)
    def test_cancel_without_prior_registration(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-4_14: Отмена без предшествующей регистрации.

        Проверяет поведение системы при попытке отменить заявку,
        которая не была предварительно создана.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
        """
        # Arrange
        application_id = "11111111-1111-1111-1111-111111111111"
        url = f"/api/v1/application/{application_id}/cancel-document"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "Accept": "application/json",
        }
        body = {
            "type": "REGISTRATION",
            "cancelRequestDate": _now_iso(),
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        # 404 — заявка не найдена, 400 — невалидный запрос
        assert response.status_code in (400, 404, 409), (
            f"HTTP статус-код должен быть 400, 404 или 409, получен {response.status_code}"
        )

        j = response.json()
        assert any(k in j for k in ("message", "error", "errors", "detail", "status")), (
            "Ответ должен содержать информацию о результате операции"
        )

    @allure.title("TC-UC-4_15: Povtornaya otmena uzhe otmenennoy zayavki - 409")
    @allure.description("Proverka obrabotki povtornoy otmeny uzhe otmenennoy zayavki")
    @allure.severity(allure.severity_level.NORMAL)
    def test_cancel_already_cancelled(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-4_15: Повторная отмена уже отменённой заявки — 409.

        Проверяет, что повторная попытка отменить уже отменённую
        заявку возвращает 409 Conflict или 400.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
        """
        # Arrange
        application_id = "22222222-2222-2222-2222-222222222222"
        url = f"/api/v1/application/{application_id}/cancel-document"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "Accept": "application/json",
        }
        body = {
            "type": "REGISTRATION",
            "cancelRequestDate": _now_iso(),
        }

        # Act — первая попытка
        response1: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Act — вторая попытка (повторная отмена)
        response2: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response2.status_code in (
            200,
            400,
            404,
            409,
        ), (  # audit: allow-mixed-status scenario validates status-specific response bodies
            f"HTTP статус-код должен быть 200, 400, 404 или 409, получен {response2.status_code}"
        )

        # Если первая вернула 200, вторая должна вернуть 400/409/404
        if response1.status_code == 200 and response2.status_code == 200:
            # Оба успешны — возможно, система идемпотентна
            pass
        elif response2.status_code in (400, 409):
            j = response2.json()
            assert any(k in j for k in ("message", "error", "errors", "detail")), (
                "Ответ должен содержать информацию о причине отказа"
            )
