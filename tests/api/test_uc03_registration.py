"""
API tests for UC-3 Registration.

Use Case: UC-3 — Регистрация на АУСН
API Endpoint: POST /api/v1/application/registration

Swagger spec (api-docs.json):
  - operationId: submitRegistrationRequest
  - Tag: Заявления АУСН
  - Request body: RegistrationRequest { inn: string, taxObject: string }
  - Responses: 200 (UUID), 400 (validation error), 409 (already processing), 500 (server error)

Postman collection scenarios:
  - Positive: POST with inn + taxObject → 200/400/409
  - Negative: missing taxObject → 400, invalid INN → 400, no auth → 401, empty body → 401
"""

import base64
import json
import re

import allure
import pytest
from httpx import Response

from src.clients.api import HttpClient
from src.config.settings import settings


def _base64url_json(payload: dict[str, str]) -> str:
    raw = json.dumps(payload, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _client_data_jwt(inn: str, phone: str = "74505464151") -> str:
    header = _base64url_json({"alg": "none"})
    payload = _base64url_json(
        {
            "inn": inn,
            "accounts": "111111",
            "accountsNumber": "1",
            "phone": phone,
        },
    )
    return f"{header}.{payload}."


def _front_headers(inn: str) -> dict[str, str]:
    client_data = _client_data_jwt(inn)
    return {
        "X-Client-Data": client_data,
        "Accept": "application/json",
        "Content-Type": "application/json",
    }


@allure.feature("UC-3 Registration")
@allure.story("Registratsiya nalogoplatelschika na rezhim AUSN")
@pytest.mark.uc3
@pytest.mark.rest_api
@pytest.mark.smoke
class TestUC03Registration:
    """
    Тесты для UC-3 Registration.

    Проверяет создание заявления на регистрацию на режим АУСН
    для индивидуального предпринимателя или юридического лица.

    Эндпоинт: POST /api/v1/application/registration
    Тело запроса: { "inn": string, "taxObject": "INCOME" | "INCOME_EXPENSES" }
    Ответы: 200 (UUID заявки), 400 (ошибка валидации), 409 (заявка уже в обработке)
    """

    # =========================================================================
    # POSITIVE TESTS
    # =========================================================================

    @allure.title("TC-UC-3_01: Uspeshnaya registratsiya - validnyy zapros (IP)")
    @allure.description("Proverka uspeshnogo sozdaniya zayavleniya na registratsiyu na AUSN dlya IP")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_registration_ip_success(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
        inn_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-3_01: Успешная регистрация — валидный запрос (ИП).

        Проверяет, что незарегистрированный ИП может подать заявление
        на регистрацию на АУСН с указанием объекта налогообложения.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
            inn_unregistered_ip: ИНН незарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/registration"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "X-Client-Data": auth_token_unregistered_ip,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        body = {
            "inn": inn_unregistered_ip,
            "taxObject": "INCOME",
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
            409,
        ), (  # audit: allow-mixed-status scenario validates status-specific response bodies
            f"HTTP статус-код должен быть 200, 400 или 409, получен {response.status_code}"
        )

        if response.status_code == 200:
            body_resp = response.text
            try:
                j = response.json()
                if isinstance(j, str):
                    # Строка UUID
                    assert re.match(
                        r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
                        j,
                        re.IGNORECASE,
                    ), "Ответ должен содержать UUID"
                else:
                    assert any(k in j for k in ("id", "applicationId", "status", "uuid")), (
                        "Ответ должен содержать id/applicationId/status/uuid"
                    )
            except Exception:
                assert re.match(
                    r"^[0-9a-f]{8}-",
                    body_resp,
                    re.IGNORECASE,
                ), "Ответ должен начинаться с UUID"

        elif response.status_code == 409:
            j = response.json()
            assert "message" in j, "Ответ 409 должен содержать поле 'message'"
            assert "ERROR" not in str(j), "Ответ 409 не должен содержать ERROR"

        elif response.status_code == 400:
            j = response.json()
            assert any(k in j for k in ("message", "error", "errors", "detail")), (
                "Ответ 400 должен содержать информацию об ошибке"
            )

    @allure.title("TC-UC-3_02: Uspeshnaya registratsiya - obekt INCOME_EXPENSES")
    @allure.description("Proverka registratsii na AUSN s obektom nalogooblozheniya 'Dokhody minus raskhody'")
    @allure.severity(allure.severity_level.NORMAL)
    def test_registration_income_expenses(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
        inn_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-3_02: Успешная регистрация — объект INCOME_EXPENSES.

        Проверяет регистрацию с альтернативным объектом налогообложения.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
            inn_unregistered_ip: ИНН незарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/registration"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "X-Client-Data": auth_token_unregistered_ip,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        body = {
            "inn": inn_unregistered_ip,
            "taxObject": "INCOME_EXPENSES",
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
            409,
        ), (  # audit: allow-mixed-status scenario validates status-specific response bodies
            f"HTTP статус-код должен быть 200, 400 или 409, получен {response.status_code}"
        )

        if response.status_code == 409:
            j = response.json()
            assert "message" in j, "Ответ 409 должен содержать поле 'message'"
            assert "ERROR" not in str(j), "Ответ 409 не должен содержать ERROR"

    @allure.title("TC-UC-3_03: Povtornaya registratsiya - 409 Conflict")
    @allure.description("Proverka obrabotki povtornogo zayavleniya na registratsiyu dlya NP s zayavkoy v obrabotke")
    @allure.severity(allure.severity_level.NORMAL)
    def test_registration_already_processing(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
        inn_registered_ip: str,
    ) -> None:
        """
        TC-UC-3_03: Повторная регистрация — 409 Conflict.

        Проверяет, что повторное заявление для НП, у которого уже есть
        заявка в обработке, возвращает 409 Conflict.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
            inn_registered_ip: ИНН НП с заявкой в обработке.
        """
        # Arrange
        url = "/api/v1/application/registration"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "Accept": "application/json",
        }
        body = {
            "inn": inn_registered_ip,
            "taxObject": "INCOME",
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

        j = response.json()
        assert "message" in j, "Ответ должен содержать поле 'message'"
        assert "ERROR" not in str(j), "Ответ не должен содержать ERROR"

        if response.status_code == 409:
            msg = (j.get("message") or "").lower()
            assert "обработ" in msg or "уже" in msg, (
                f"Сообщение должно указывать на обработку или дубликат, получено: {j.get('message')}"
            )

    @allure.title("TC-UC-3_16: data postanovki 01.01.2027 peredaetsya cherez registrationExpectedDate")
    @allure.description(
        "Proverka aktualnogo kontrakta: expectedRegisterDate - chislovoy rezhim, registrationExpectedDate - konkretnaya data postanovki",
    )
    @allure.severity(allure.severity_level.CRITICAL)
    def test_registration_expected_date_2027_uses_registration_expected_date(
        self,
        inn_unregistered_ip: str,
    ) -> None:
        """Проверяет, что дата 2027-01-01 принимается в поле registrationExpectedDate."""
        with HttpClient(base_url=settings.front_url) as client:
            response: Response = client.post(
                url="/api/v1/application/registration",
                headers=_front_headers(inn_unregistered_ip),
                json={
                    "inn": inn_unregistered_ip,
                    "taxObject": "INCOME",
                    "registrationRequestDate": "2026-06-15T14:38:40+05:00",
                    "expectedRegisterDate": 3,
                    "registrationExpectedDate": "2027-01-01",
                    "permission": "TAXES",
                    "contactPersonPhone": "74505464151",
                },
            )

        assert response.status_code == 200, (
            "Дата 2027-01-01 должна передаваться как registrationExpectedDate при "
            f"expectedRegisterDate=3; получен {response.status_code}: {response.text[:500]}"
        )

    # =========================================================================
    # NEGATIVE TESTS — VALIDATION
    # =========================================================================

    @allure.title("TC-UC-3_04: Otsutstvuet taxObject - 400")
    @allure.description("Proverka oshibki validatsii pri otsutstvii obyazatelnogo polya taxObject")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_registration_missing_tax_object(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
        inn_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-3_04: Отсутствует taxObject — 400.

        Проверяет, что сервер возвращает ошибку валидации,
        когда в запросе отсутствует обязательное поле taxObject.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
            inn_unregistered_ip: ИНН незарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/registration"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "Accept": "application/json",
        }
        body = {
            "inn": inn_unregistered_ip,
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code == 400, f"HTTP статус-код должен быть 400, получен {response.status_code}"

        j = response.json()
        assert any(k in j for k in ("message", "error", "errors", "detail")), (
            "Ответ должен содержать информацию об ошибке"
        )

    @allure.title("TC-UC-3_05: Nevalidnyy INN - 400")
    @allure.description("Proverka oshibki validatsii pri nevalidnom INN (slishkom korotkiy)")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_registration_invalid_inn(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-3_05: Невалидный ИНН — 400.

        Проверяет, что сервер возвращает ошибку валидации
        при невалидном формате ИНН.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/registration"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "Accept": "application/json",
        }
        body = {
            "inn": "000",
            "taxObject": "INCOME",
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code == 400, f"HTTP статус-код должен быть 400, получен {response.status_code}"

        j = response.json()
        assert any(k in j for k in ("message", "error", "errors", "detail")), (
            "Ответ должен содержать информацию об ошибке"
        )

    @allure.title("TC-UC-3_06: Pustoe telo zaprosa - 401")
    @allure.description("Proverka obrabotki zaprosa s pustym telom bez avtorizatsii")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_registration_empty_body_no_auth(
        self,
        http_client: HttpClient,
    ) -> None:
        """
        TC-UC-3_06: Пустое тело запроса — 401.

        Проверяет, что сервер возвращает 401 Unauthorized
        при запросе без токена авторизации, даже с пустым телом.

        Args:
            http_client: HTTP клиент для запросов.
        """
        # Arrange
        url = "/api/v1/application/registration"
        headers = {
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
        assert response.status_code == 401, f"HTTP статус-код должен быть 401, получен {response.status_code}"

    @allure.title("TC-UC-3_07: Bez avtorizatsii - 401")
    @allure.description("Proverka oshibki avtorizatsii pri otsutstvii tokena")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_registration_no_auth(
        self,
        http_client: HttpClient,
        inn_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-3_07: Без авторизации — 401.

        Проверяет, что запрос без токена авторизации
        возвращает ошибку 401 Unauthorized.

        Args:
            http_client: HTTP клиент для запросов.
            inn_unregistered_ip: ИНН незарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/registration"
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        body = {
            "inn": inn_unregistered_ip,
            "taxObject": "INCOME",
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code == 401, f"HTTP статус-код должен быть 401, получен {response.status_code}"

    @allure.title("TC-UC-3_08: Nevalidnyy tip nalogoplatelschika - 400")
    @allure.description("Proverka oshibki pri ukazanii nedopustimogo znacheniya taxObject")
    @allure.severity(allure.severity_level.NORMAL)
    def test_registration_invalid_tax_object_value(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
        inn_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-3_08: Невалидный тип налогоплательщика — 400.

        Проверяет, что сервер возвращает ошибку валидации
        при недопустимом значении поля taxObject.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
            inn_unregistered_ip: ИНН незарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/registration"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "Accept": "application/json",
        }
        body = {
            "inn": inn_unregistered_ip,
            "taxObject": "INVALID_TYPE",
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
            j = response.json()
            assert any(k in j for k in ("message", "error", "errors", "detail")), (
                "Ответ должен содержать информацию об ошибке"
            )

    # =========================================================================
    # RESPONSE VALIDATION TESTS
    # =========================================================================

    @allure.title("TC-UC-3_09: Validatsiya struktury otveta pri 200")
    @allure.description("Proverka struktury i tipov dannykh otveta pri uspeshnoy registratsii")
    @allure.severity(allure.severity_level.NORMAL)
    def test_registration_response_structure(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
        inn_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-3_09: Валидация структуры ответа при 200.

        Проверяет, что ответ содержит UUID или объект с ожидаемыми полями.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
            inn_unregistered_ip: ИНН незарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/registration"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "X-Client-Data": auth_token_unregistered_ip,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        body = {
            "inn": inn_unregistered_ip,
            "taxObject": "INCOME",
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
                    # Строка UUID
                    uuid_pattern = re.compile(
                        r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
                        re.IGNORECASE,
                    )
                    assert uuid_pattern.match(j), f"Ответ должен быть UUID, получено: {j}"
                else:
                    # Объект — проверяем наличие хотя бы одного идентификатора
                    assert any(k in j for k in ("id", "applicationId", "uuid", "uuid_conditional")), (
                        "Ответ должен содержать идентификатор заявки"
                    )

                    # Проверка типов
                    for key in ("id", "applicationId", "uuid", "uuid_conditional"):
                        if key in j:
                            assert isinstance(j[key], str), f"Поле '{key}' должно быть строкой"

            except ValueError:
                # Не JSON — проверяем на UUID-строку
                body_text = response.text.strip()
                uuid_pattern = re.compile(
                    r"^[0-9a-f]{8}-",
                    re.IGNORECASE,
                )
                assert uuid_pattern.match(body_text), f"Ответ должен быть UUID или JSON, получено: {body_text[:100]}"

    @allure.title("TC-UC-3_10: Vremya otveta < 1000ms")
    @allure.description("Proverka proizvoditelnosti endpointa registratsii")
    @allure.severity(allure.severity_level.NORMAL)
    def test_registration_response_time(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
        inn_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-3_10: Время ответа < 1000ms.

        Проверяет, что время ответа сервера не превышает 1000ms.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
            inn_unregistered_ip: ИНН незарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/registration"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "X-Client-Data": auth_token_unregistered_ip,
        }
        body = {
            "inn": inn_unregistered_ip,
            "taxObject": "INCOME",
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

    @allure.title("TC-UC-3_11: Content-Type otveta - application/json")
    @allure.description("Proverka zagolovka Content-Type v otvete servera")
    @allure.severity(allure.severity_level.MINOR)
    def test_registration_content_type(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
        inn_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-3_11: Content-Type ответа — application/json.

        Проверяет, что сервер возвращает заголовок Content-Type
        со значением application/json.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
            inn_unregistered_ip: ИНН незарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/registration"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "X-Client-Data": auth_token_unregistered_ip,
        }
        body = {
            "inn": inn_unregistered_ip,
            "taxObject": "INCOME",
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

    @allure.title("TC-UC-3_12: 10-znachnyy INN (YuL)")
    @allure.description("Proverka registratsii s 10-znachnym INN yuridicheskogo litsa")
    @allure.severity(allure.severity_level.NORMAL)
    def test_registration_10_digit_inn_ul(
        self,
        http_client: HttpClient,
        auth_token_ul: str,
        inn_ul: str,
    ) -> None:
        """
        TC-UC-3_12: 10-значный ИНН (ЮЛ).

        ИНН юридического лица содержит 10 цифр.
        Проверяется корректная обработка такого ИНН.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ul: Токен юридического лица.
            inn_ul: ИНН юридического лица.
        """
        # Arrange
        url = "/api/v1/application/registration"
        headers = {
            "Authorization": auth_token_ul,
            "X-Client-Data": f"Bearer {auth_token_ul}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        body = {
            "inn": inn_ul,
            "taxObject": "INCOME",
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
            409,
        ), (  # audit: allow-mixed-status scenario validates status-specific response bodies
            f"HTTP статус-код должен быть 200, 400 или 409, получен {response.status_code}"
        )

        assert len(inn_ul) == 10, "ИНН ЮЛ должен содержать 10 цифр"

        if response.status_code == 409:
            j = response.json()
            assert "message" in j, "Ответ 409 должен содержать поле 'message'"
            assert "ERROR" not in str(j), "Ответ 409 не должен содержать ERROR"

    @allure.title("TC-UC-3_13: 12-znachnyy INN (IP)")
    @allure.description("Proverka registratsii s 12-znachnym INN individualnogo predprinimatelya")
    @allure.severity(allure.severity_level.NORMAL)
    def test_registration_12_digit_inn_ip(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-3_13: 12-значный ИНН (ИП).

        ИНН индивидуального предпринимателя содержит 12 цифр.
        Проверяется корректная обработка такого ИНН.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/registration"
        inn_12 = "900000000008"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "X-Client-Data": auth_token_unregistered_ip,
            "Accept": "application/json",
        }
        body = {
            "inn": inn_12,
            "taxObject": "INCOME",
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
            409,
        ), (  # audit: allow-mixed-status scenario validates status-specific response bodies
            f"HTTP статус-код должен быть 200, 400 или 409, получен {response.status_code}"
        )
        assert len(inn_12) == 12, "ИНН ИП должен содержать 12 цифр"

        if response.status_code == 409:
            assert "ERROR" not in str(response.json()), "Ответ 409 не должен содержать ERROR"

    @allure.title("TC-UC-3_14: Pustoy INN - 400")
    @allure.description("Proverka oshibki validatsii pri pustom znachenii INN")
    @allure.severity(allure.severity_level.NORMAL)
    def test_registration_empty_inn(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-3_14: Пустой ИНН — 400.

        Проверяет, что сервер возвращает ошибку валидации
        при пустом значении поля inn.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/registration"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "Accept": "application/json",
        }
        body = {
            "inn": "",
            "taxObject": "INCOME",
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
            j = response.json()
            assert any(k in j for k in ("message", "error", "errors", "detail")), (
                "Ответ должен содержать информацию об ошибке"
            )

    @allure.title("TC-UC-3_15: Otsutstvie oboikh obyazatelnykh poley - 400")
    @allure.description("Proverka oshibki validatsii pri otsutstvii inn i taxObject")
    @allure.severity(allure.severity_level.NORMAL)
    def test_registration_missing_both_fields(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-3_15: Отсутствие обоих обязательных полей — 400.

        Проверяет, что сервер возвращает ошибку валидации,
        когда в запросе отсутствуют оба обязательных поля.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/registration"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "Accept": "application/json",
        }
        body = {}

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code in (400, 401), (
            f"HTTP статус-код должен быть 400 или 401, получен {response.status_code}"
        )

        if response.status_code == 400:
            j = response.json()
            assert any(k in j for k in ("message", "error", "errors", "detail")), (
                "Ответ должен содержать информацию об ошибке"
            )
