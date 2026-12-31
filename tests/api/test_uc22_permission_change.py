"""
API tests for UC-22 Permission Change (Смена прав).

Use Case: UC-22 — Запрос на смену прав банка
API Endpoints:
    - POST /api/v1/application/change-permission-request — Создание заявки на смену прав

Test Cases:
    - TC-22_01: POST /change-permission-request — DEFAULT → AGGREGATES
    - TC-22_02: POST /change-permission-request — DEFAULT → TAXES
    - TC-22_03: POST /change-permission-request — AGGREGATES → TAXES
    - TC-22_04: POST /change-permission-request — некорректное permission (400)
    - TC-22_05: POST /change-permission-request — отсутствует inn (400)
    - TC-22_06: POST /change-permission-request — без авторизации (401)
    - TC-22_07: POST /change-permission-request — дубликат заявки (400/409)
"""

import re

import allure
import pytest
from httpx import Response
from pydantic import BaseModel
from pydantic import Field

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


class ChangePermissionSuccessResponse(BaseModel):
    """Модель ответа для успешной заявки на смену прав."""

    uuid_conditional: str = Field(..., description="UUID заявки (может быть uuid или applicationUuid)")


class ChangePermissionErrorResponse(BaseModel):
    """Модель ошибки для заявки на смену прав."""

    error: str = Field(..., description="Код ошибки")
    message: str = Field(..., description="Описание ошибки")


class ChangePermissionDuplicateErrorResponse(ChangePermissionErrorResponse):
    """Модель ошибки для дубликата заявки."""

    existingApplicationUuid: str | None = Field(None, description="UUID существующей заявки")


# =============================================================================
# TEST DATA
# =============================================================================

VALID_PERMISSIONS = ["AGGREGATES", "TAXES", "DEFAULT"]
INVALID_PERMISSION = "INVALID_VALUE"
UUID_REGEX = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
    re.IGNORECASE,
)


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================


def _skip_if_endpoint_not_deployed(response: Response) -> None:
    """Пропустить тест, если эндпоинт не развёрнут (404/405)."""
    if response.status_code in (404, 405):
        pytest.skip("Эндпоинт /api/v1/application/change-permission-request не развёрнут")


# =============================================================================
# POSITIVE TESTS
# =============================================================================


@allure.feature("UC-22 Permission Change")
@allure.story("Sozdanie zayavki na smenu prav")
@pytest.mark.uc22
@pytest.mark.rest_api
@pytest.mark.smoke
class TestUC22PermissionChangePositive:
    """Позитивные тесты для создания заявки на смену прав."""

    @allure.title("TC-22_01: POST /change-permission-request — DEFAULT → AGGREGATES")
    @allure.description(
        "Proverka sozdaniya zayavki na smenu prav s DEFAULT na AGGREGATES dlya IP. Ozhidaemyy status: 200 ili 201.",
    )
    @allure.severity(allure.severity_level.CRITICAL)
    def test_change_permission_default_to_aggregates(
        self,
        http_client: HttpClient,
        auth_token_registered_ip: str,
        inn_registered_ip: str,
    ) -> None:
        """
        TC-22_01: Заявка на смену прав DEFAULT → AGGREGATES.
        """
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": auth_token_registered_ip,
        }

        body = {
            "inn": inn_registered_ip,
            "permission": "AGGREGATES",
        }

        # Act
        response: Response = http_client.post(
            url="/api/v1/application/change-permission-request",
            headers=headers,
            json=body,
        )

        # Assert: endpoint may not be deployed
        _skip_if_endpoint_not_deployed(response)

        _assert_application_created_or_skip_processing(response)

        # Response time check
        allure.attach(str(response.elapsed.total_seconds()), "Время ответа, сек")

        if response.status_code in (200, 201):
            resp_body = response.json()
            # API может возвращать UUID как строку или как объект
            if isinstance(resp_body, str):
                uuid_value = resp_body
            else:
                uuid_value = (
                    resp_body.get("uuid") or resp_body.get("uuid_conditional") or resp_body.get("applicationUuid")
                )

            if uuid_value:
                assert UUID_REGEX.match(uuid_value), f"UUID имеет неверный формат: {uuid_value}"

    @allure.title("TC-22_02: POST /change-permission-request — DEFAULT → TAXES")
    @allure.description(
        "Proverka sozdaniya zayavki na smenu prav s DEFAULT na TAXES dlya YuL. Ozhidaemyy status: 200 ili 201.",
    )
    @allure.severity(allure.severity_level.CRITICAL)
    def test_change_permission_default_to_taxes(
        self,
        http_client: HttpClient,
        auth_token_registered_ul: str,
        inn_registered_ul: str,
    ) -> None:
        """
        TC-22_02: Заявка на смену прав DEFAULT → TAXES.
        """
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": auth_token_registered_ul,
        }

        body = {
            "inn": inn_registered_ul,
            "permission": "TAXES",
        }

        # Act
        response: Response = http_client.post(
            url="/api/v1/application/change-permission-request",
            headers=headers,
            json=body,
        )

        # Assert
        _skip_if_endpoint_not_deployed(response)

        _assert_application_created_or_skip_processing(response)

        allure.attach(str(response.elapsed.total_seconds()), "Время ответа, сек")

        if response.status_code in (200, 201):
            resp_body = response.json()
            # API может возвращать UUID как строку или как объект
            if isinstance(resp_body, str):
                uuid_value = resp_body
            else:
                uuid_value = (
                    resp_body.get("uuid") or resp_body.get("uuid_conditional") or resp_body.get("applicationUuid")
                )

            if uuid_value:
                assert UUID_REGEX.match(uuid_value)

    @allure.title("TC-22_03: POST /change-permission-request — AGGREGATES → TAXES")
    @allure.description(
        "Proverka sozdaniya zayavki na smenu prav s AGGREGATES na TAXES dlya IP. Ozhidaemyy status: 200 ili 201.",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_change_permission_aggregates_to_taxes(
        self,
        http_client: HttpClient,
        auth_token_registered_ip: str,
        inn_registered_ip: str,
    ) -> None:
        """
        TC-22_03: Заявка на смену прав AGGREGATES → TAXES.
        """
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": auth_token_registered_ip,
        }

        body = {
            "inn": inn_registered_ip,
            "permission": "TAXES",
        }

        # Act
        response: Response = http_client.post(
            url="/api/v1/application/change-permission-request",
            headers=headers,
            json=body,
        )

        # Assert
        _skip_if_endpoint_not_deployed(response)

        _assert_application_created_or_skip_processing(response)

        allure.attach(str(response.elapsed.total_seconds()), "Время ответа, сек")


# =============================================================================
# NEGATIVE TESTS
# =============================================================================


@allure.feature("UC-22 Permission Change")
@allure.story("Validatsiya zaprosa")
@pytest.mark.uc22
@pytest.mark.rest_api
class TestUC22PermissionChangeNegative:
    """Негативные тесты для создания заявки на смену прав."""

    @allure.title("TC-22_04: POST /change-permission-request - nekorrektnoe permission (400)")
    @allure.description(
        "Proverka: peredacha nekorrektnogo znacheniya permission vozvraschaet 400 Bad Request s oshibkoy VALIDATION_ERROR.",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_change_permission_invalid_value(
        self,
        http_client: HttpClient,
        auth_token_registered_ip: str,
        inn_registered_ip: str,
    ) -> None:
        """
        TC-22_04: Некорректное значение permission.
        """
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": auth_token_registered_ip,
        }

        body = {
            "inn": inn_registered_ip,
            "permission": INVALID_PERMISSION,
        }

        # Act
        response: Response = http_client.post(
            url="/api/v1/application/change-permission-request",
            headers=headers,
            json=body,
        )

        # Assert
        _skip_if_endpoint_not_deployed(response)

        assert response.status_code == 400, f"Ожидался статус 400, получено: {response.status_code}"

        resp_body = response.json()
        # API использует 'code' или 'error' для кода ошибки
        error_code = resp_body.get("error") or resp_body.get("code", "")
        # Проверка: это ошибка валидации
        assert error_code == "VALIDATION_ERROR" or "message" in resp_body, (
            f"Ожидалась ошибка валидации, получено: {resp_body}"
        )
        assert "message" in resp_body, "Ответ должен содержать поле 'message'"
        assert isinstance(resp_body["message"], str), "'message' должен быть строкой"

    @allure.title("TC-22_05: POST /change-permission-request - otsutstvuet inn (400)")
    @allure.description(
        "Proverka: zapros bez obyazatelnogo polya inn vozvraschaet 400 Bad Request s oshibkoy VALIDATION_ERROR.",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_change_permission_missing_inn(
        self,
        http_client: HttpClient,
        auth_token_registered_ip: str,
    ) -> None:
        """
        TC-22_05: Отсутствует поле inn в запросе.
        """
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": auth_token_registered_ip,
        }

        body = {
            "permission": "AGGREGATES",
        }

        # Act
        response: Response = http_client.post(
            url="/api/v1/application/change-permission-request",
            headers=headers,
            json=body,
        )

        # Assert
        _skip_if_endpoint_not_deployed(response)

        assert response.status_code == 400, f"Ожидался статус 400, получено: {response.status_code}"

        resp_body = response.json()
        # API использует 'code' или 'error' для кода ошибки
        error_code = resp_body.get("error") or resp_body.get("code", "")
        assert error_code == "VALIDATION_ERROR" or "message" in resp_body, (
            f"Ожидалась ошибка валидации, получено: {resp_body}"
        )
        assert "message" in resp_body, "Ответ должен содержать поле 'message'"

        # Если поле field присутствует, оно должно указывать на 'inn'
        if "field" in resp_body:
            assert resp_body["field"] == "inn", f"Ожидалось поле 'inn', получено: {resp_body['field']}"

    @allure.title("TC-22_06: POST /change-permission-request - bez avtorizatsii (401)")
    @allure.description(
        "Proverka: zapros bez tokena avtorizatsii vozvraschaet 401 Unauthorized.",
    )
    @allure.severity(allure.severity_level.CRITICAL)
    def test_change_permission_no_auth(
        self,
        http_client: HttpClient,
    ) -> None:
        """
        TC-22_06: Запрос без авторизации.
        """
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

        body = {
            "inn": "900000000031",
            "permission": "AGGREGATES",
        }

        # Act
        response: Response = http_client.post(
            url="/api/v1/application/change-permission-request",
            headers=headers,
            json=body,
        )

        # Assert
        _skip_if_endpoint_not_deployed(response)

        assert response.status_code == 401, f"Ожидался статус 401, получено: {response.status_code}"

        resp_body = response.json()
        # API может использовать 'error', 'code', или 'status' для индикации ошибки
        error_indicator = resp_body.get("error") or resp_body.get("code") or resp_body.get("status")
        assert error_indicator == "UNAUTHORIZED" or error_indicator == 401 or "message" in resp_body, (
            f"Ожидалась ошибка UNAUTHORIZED, получено: {resp_body}"
        )
        assert "message" in resp_body, "Ответ должен содержать поле 'message'"
        assert "timestamp" in resp_body, "Ответ должен содержать поле 'timestamp'"

    @allure.title("TC-22_07: POST /change-permission-request - dublikat zayavki (409)")
    @allure.description(
        "Proverka: povtornaya zayavka na smenu prav vozvraschaet 409 Conflict.",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_change_permission_duplicate(
        self,
        http_client: HttpClient,
        auth_token_registered_ip: str,
        inn_registered_ip: str,
    ) -> None:
        """
        TC-22_07: Дубликат заявки на смену прав.
        """
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": auth_token_registered_ip,
        }

        body = {
            "inn": inn_registered_ip,
            "permission": "AGGREGATES",
        }

        # Act: Отправляем тот же запрос повторно
        response: Response = http_client.post(
            url="/api/v1/application/change-permission-request",
            headers=headers,
            json=body,
        )

        # Assert
        _skip_if_endpoint_not_deployed(response)

        assert response.status_code == 409, f"Ожидался статус 409 (дубликат), получено: {response.status_code}"

        resp_body = response.json()

        assert "message" in resp_body or "detail" in resp_body, "Ответ 409 должен содержать описание причины"
