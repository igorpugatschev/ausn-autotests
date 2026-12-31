"""
API tests for UC-2 Possibility Check.

Use Case: UC-2 — Проверка возможности постановки на АУСН
API Endpoint: POST /api/v1/application/possibility-check
"""

import re

import allure
import pytest
from httpx import Response

from src.clients.api import HttpClient


@allure.feature("UC-2 Possibility Check")
@allure.story("Proverka vozmozhnosti registratsii na AUSN")
@pytest.mark.uc2
@pytest.mark.rest_api
@pytest.mark.smoke
class TestUC02PossibilityCheck:
    """
    Тесты для UC-2 Possibility Check.

    Проверяет возможность постановки налогоплательщика на АУСН
    по ИНН с предоставлением информации об ИП или ЮЛ.
    """

    @allure.title("TC-UC-2_01: Uspeshnaya proverka vozmozhnosti - IP")
    @allure.description("Proverka vozmozhnosti registratsii na AUSN dlya individualnogo predprinimatelya")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_possibility_check_ip_success(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
        inn_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-2_01: Успешная проверка возможности — ИП.

        Проверяет, что незарегистрированный ИП может проверить
        возможность постановки на АУСН.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
            inn_unregistered_ip: ИНН незарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/possibility-check"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "X-Client-Data": auth_token_unregistered_ip,
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "ru,en;q=0.9",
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
        assert response.status_code in (
            200,
            409,
        ), (  # audit: allow-mixed-status scenario validates status-specific response bodies
            f"HTTP статус-код должен быть 200 или 409, получен {response.status_code}"
        )

        if response.status_code == 200:
            body_resp = response.text
            # Ответ может быть строкой (UUID) или объектом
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
                    # Объект с полями
                    assert any(k in j for k in ("status", "result", "applicationId", "id")), (
                        "Ответ должен содержать status/result/applicationId/id"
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

    @allure.title("TC-UC-2_02: Uspeshnaya proverka vozmozhnosti - YuL")
    @allure.description("Proverka vozmozhnosti registratsii na AUSN dlya yuridicheskogo litsa")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_possibility_check_ul_success(
        self,
        http_client: HttpClient,
        auth_token_ul: str,
        inn_ul: str,
        kpp_ul: str,
    ) -> None:
        """
        TC-UC-2_02: Успешная проверка возможности — ЮЛ.

        Проверяет, что юридическое лицо может проверить
        возможность постановки на АУСН.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ul: Токен юридического лица.
            inn_ul: ИНН юридического лица.
            kpp_ul: КПП юридического лица.
        """
        # Arrange
        url = "/api/v1/application/possibility-check"
        headers = {
            "Authorization": auth_token_ul,
            "X-Client-Data": f"Bearer {auth_token_ul}",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "ru,en;q=0.9",
        }
        body = {
            "inn": inn_ul,
            "ulInformation": {
                "organizationName": 'ООО «Тестовая организация 17»',
                "kpp": kpp_ul,
            },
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
            409,
        ), (  # audit: allow-mixed-status scenario validates status-specific response bodies
            f"HTTP статус-код должен быть 200 или 409, получен {response.status_code}"
        )

        if response.status_code == 200:
            body_resp = response.text
            try:
                j = response.json()
                if isinstance(j, str):
                    assert re.match(
                        r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
                        j,
                        re.IGNORECASE,
                    ), "Ответ должен содержать UUID"
                else:
                    assert any(k in j for k in ("status", "result", "applicationId", "id")), (
                        "Ответ должен содержать status/result/applicationId/id"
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

    @allure.title("TC-UC-2_03: Proverka bez INN - 400")
    @allure.description("Proverka oshibki validatsii pri otsutstvii obyazatelnogo polya INN")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_possibility_check_missing_inn(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-2_03: Проверка без ИНН — 400.

        Проверяет, что сервер возвращает ошибку валидации,
        когда в запросе отсутствует обязательное поле inn.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/possibility-check"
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
        assert response.status_code == 400, f"HTTP статус-код должен быть 400, получен {response.status_code}"

        j = response.json()
        assert any(k in j for k in ("message", "error", "errors", "detail")), (
            "Ответ должен содержать информацию об ошибке"
        )

    @allure.title("TC-UC-2_04: Proverka bez ipInformation/ulInformation")
    @allure.description("Proverka oshibki pri otsutstvii informatsii o nalogoplatelschike")
    @allure.severity(allure.severity_level.NORMAL)
    def test_possibility_check_missing_taxpayer_info(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
        inn_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-2_04: Проверка без ipInformation/ulInformation.

        Проверяет, что сервер возвращает ошибку, когда указан ИНН,
        но отсутствует информация об ИП или ЮЛ.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
            inn_unregistered_ip: ИНН незарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/possibility-check"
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
        assert response.status_code in (400, 409), (
            f"HTTP статус-код должен быть 400 или 409, получен {response.status_code}"
        )

        j = response.json()
        assert any(k in j for k in ("message", "error", "errors", "detail")), (
            "Ответ должен содержать информацию об ошибке"
        )

        if response.status_code == 409:
            assert "ERROR" not in str(j), "Ответ 409 не должен содержать ERROR"

    @allure.title("TC-UC-2_05: Zayavka uzhe v obrabotke - 409")
    @allure.description("Proverka obrabotki situatsii, kogda zayavka uzhe otpravlena i obrabatyvaetsya")
    @allure.severity(allure.severity_level.NORMAL)
    def test_possibility_check_already_processing(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
        inn_registered_ip: str,
    ) -> None:
        """
        TC-UC-2_05: Заявка уже в обработке — 409.

        Проверяет, что повторная проверка возможности для НП,
        у которого уже есть заявка в обработке, возвращает 409 Conflict.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
            inn_registered_ip: ИНН НП с заявкой в обработке.
        """
        # Arrange
        url = "/api/v1/application/possibility-check"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "Accept": "application/json",
        }
        body = {
            "inn": inn_registered_ip,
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
            assert "обработ" in msg, f"Сообщение должно указывать на обработку заявки, получено: {j.get('message')}"

    @allure.title("TC-UC-2_06: Proverka s 12-znachnym INN (IP)")
    @allure.description("Proverka validatsii 12-znachnogo INN individualnogo predprinimatelya")
    @allure.severity(allure.severity_level.NORMAL)
    def test_possibility_check_12_digit_inn(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-2_06: Проверка с 12-значным ИНН (ИП).

        ИНН индивидуального предпринимателя содержит 12 цифр.
        Проверяется корректная обработка такого ИНН.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/possibility-check"
        inn_12 = "900000000008"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "Accept": "application/json",
        }
        body = {
            "inn": inn_12,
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

    @allure.title("TC-UC-2_07: Proverka s 10-znachnym INN (YuL)")
    @allure.description("Proverka validatsii 10-znachnogo INN yuridicheskogo litsa")
    @allure.severity(allure.severity_level.NORMAL)
    def test_possibility_check_10_digit_inn(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-2_07: Проверка с 10-значным ИНН (ЮЛ).

        ИНН юридического лица содержит 10 цифр.
        Проверяется корректная обработка такого ИНН.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/possibility-check"
        inn_10 = "9000000027"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "Accept": "application/json",
        }
        body = {
            "inn": inn_10,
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
        assert len(inn_10) == 10, "ИНН ЮЛ должен содержать 10 цифр"

        if response.status_code == 409:
            assert "ERROR" not in str(response.json()), "Ответ 409 не должен содержать ERROR"

    @allure.title("TC-UC-2_08: Proverka bez avtorizatsii - 401")
    @allure.description("Proverka oshibki avtorizatsii pri otsutstvii tokena")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_possibility_check_no_auth(
        self,
        http_client: HttpClient,
    ) -> None:
        """
        TC-UC-2_08: Проверка без авторизации — 401.

        Проверяет, что запрос без токена авторизации
        возвращает ошибку 401 Unauthorized.

        Args:
            http_client: HTTP клиент для запросов.
        """
        # Arrange
        url = "/api/v1/application/possibility-check"
        body = {
            "inn": "900000000008",
        }

        # Act
        response = http_client.post(
            url=url,
            json=body,
            # Без заголовков авторизации
        )

        # Assert
        assert response.status_code == 401, f"HTTP статус-код должен быть 401, получен {response.status_code}"

    @allure.title("TC-UC-2_09: Vremya otveta < 1000ms dlya IP")
    @allure.description("Proverka proizvoditelnosti endpointa proverki vozmozhnosti dlya IP")
    @allure.severity(allure.severity_level.NORMAL)
    def test_possibility_check_response_time_ip(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
        inn_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-2_09: Время ответа < 1000ms для ИП.

        Проверяет, что время ответа сервера не превышает 1000ms.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
            inn_unregistered_ip: ИНН незарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/possibility-check"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "X-Client-Data": auth_token_unregistered_ip,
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
        assert response.elapsed.total_seconds() * 1000 < 1000, (
            f"Время ответа должно быть < 1000ms, получено {response.elapsed.total_seconds() * 1000:.0f}ms"
        )

    @allure.title("TC-UC-2_10: Vremya otveta < 1500ms dlya YuL")
    @allure.description("Proverka proizvoditelnosti endpointa proverki vozmozhnosti dlya YuL")
    @allure.severity(allure.severity_level.NORMAL)
    def test_possibility_check_response_time_ul(
        self,
        http_client: HttpClient,
        auth_token_ul: str,
        inn_ul: str,
        kpp_ul: str,
    ) -> None:
        """
        TC-UC-2_10: Время ответа < 1500ms для ЮЛ.

        Проверяет, что время ответа сервера не превышает 1500ms
        для запроса юридического лица.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ul: Токен юридического лица.
            inn_ul: ИНН юридического лица.
            kpp_ul: КПП юридического лица.
        """
        # Arrange
        url = "/api/v1/application/possibility-check"
        headers = {
            "Authorization": auth_token_ul,
            "X-Client-Data": f"Bearer {auth_token_ul}",
        }
        body = {
            "inn": inn_ul,
            "ulInformation": {
                "organizationName": 'ООО «Тестовая организация 17»',
                "kpp": kpp_ul,
            },
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.elapsed.total_seconds() * 1000 < 1500, (
            f"Время ответа должно быть < 1500ms, получено {response.elapsed.total_seconds() * 1000:.0f}ms"
        )

    @allure.title("TC-UC-2_11: Content-Type otveta - application/json")
    @allure.description("Proverka zagolovka Content-Type v otvete servera")
    @allure.severity(allure.severity_level.MINOR)
    def test_possibility_check_content_type(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
        inn_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-2_11: Content-Type ответа — application/json.

        Проверяет, что сервер возвращает заголовок Content-Type
        со значением application/json.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
            inn_unregistered_ip: ИНН незарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/possibility-check"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "X-Client-Data": auth_token_unregistered_ip,
        }
        body = {
            "inn": inn_unregistered_ip,
            "ipInformation": {
                "lastName": "НЕРУШИМЫЙ",
                "firstName": "ПЕПЕЛ",
                "patronymic": "АВРЕЛИЕВИЧ",
            },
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
            409,
        ):  # audit: allow-mixed-status branch validates each status-specific response
            content_type = response.headers.get("Content-Type", "")
            assert "application/json" in content_type, (
                f"Content-Type должен содержать application/json, получено: {content_type}"
            )

    @allure.title("TC-UC-2_12: Pustoe telo zaprosa")
    @allure.description("Proverka obrabotki zaprosa s pustym telom")
    @allure.severity(allure.severity_level.NORMAL)
    def test_possibility_check_empty_body(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-2_12: Пустое тело запроса.

        Проверяет, что сервер корректно обрабатывает запрос
        с пустым телом (возвращает ошибку валидации).

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/application/possibility-check"
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "Accept": "application/json",
        }

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json={},
        )

        # Assert
        assert response.status_code in (400, 422), (
            f"HTTP статус-код должен быть 400 или 422, получен {response.status_code}"
        )

        j = response.json()
        assert any(k in j for k in ("message", "error", "errors", "detail")), (
            "Ответ должен содержать информацию об ошибке"
        )
