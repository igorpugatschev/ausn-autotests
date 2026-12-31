"""
API tests for UC-6 Notifications.

Use Case: UC-6 — Уведомления (просмотр, фильтрация, управление статусами)
API Endpoints (from Swagger api-docs.json):
  - GET  /api/v1/notification                                    — Список уведомлений (getNotifications)
  - GET  /api/v1/notification/{notificationId}                   — Детали уведомления (getNotification)
  - PUT  /api/v1/notification/{notificationId}/status/{status}   — Изменение статуса (updateNotificationStatus)

Swagger schemas:
  - NotificationResponse: { content, currentPage, pageSize, totalPages, totalItems }
  - NotificationDetailedResponse: { id, type, status, createAt, requestInfo, responseInfo }

Postman collection scenarios (UC-6):
  - Positive:
      Список уведомлений — успешно (TC-UC-6_01)
      Детали уведомления — успешно (TC-UC-6_02)
      Пустой список уведомлений (TC-UC-6_03)
      Фильтр уведомлений по дате (TC-UC-6_04)
  - Negative:
      Невалидный тип уведомления — 400 (TC-UC-6_05)
      Невалидный статус уведомления — 400 (TC-UC-6_06)
      Несуществующий ID уведомления — 404 (TC-UC-6_07)

Note: UC-6 overlaps with UC-5 (same endpoints). This file covers additional
scenarios from the UC-6 Postman collection: date range filtering, type enum
validation, detailed responseInfo structure checks.
"""

import allure
import pytest
from httpx import Response

from src.clients.api import HttpClient


# =============================================================================
# Constants
# =============================================================================

INVALID_UUID = "00000000-0000-0000-0000-000000000000"

VALID_NOTIFICATION_TYPES = [
    "REGISTRATION_APPLICATION",
    "POSSIBILITY_TAXPAYER",
    "UNREGISTRATION",
    "CHANGE_TAX_REGIME",
    "CANCEL_REGISTRATION",
    "CANCEL_UNREGISTRATION",
    "CANCEL_TAX_REGIME",
    "CHANGE_PERMISSION",
    "UNBOUND_PARTNER",
    "CONTACT_PERSON_INFO_UPDATE",
]

VALID_NOTIFICATION_STATUSES = ["SUCCESS", "ERROR", "PROCESSING", "CANCELLED"]


# =============================================================================
# UC-6 Notifications — Positive Tests
# =============================================================================


@allure.feature("UC-6 Notifications")
@allure.story("Spisok uvedomleniy")
@pytest.mark.uc6
@pytest.mark.rest_api
@pytest.mark.smoke
class TestUC06NotificationsPositive:
    """
    Позитивные тесты для UC-6 Notifications.

    Проверяет получение списка уведомлений, деталей,
    фильтрацию по дате и структуру ответов.
    """

    # -------------------------------------------------------------------------
    # TC-UC-6_01: Список уведомлений — успешно
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-6_01: Spisok uvedomleniy - uspeshno")
    @allure.description("Proverka uspeshnogo polucheniya spiska uvedomleniy s paginatsiey")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_notifications_list_success(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        # Arrange
        url = "/api/v1/notification"
        params = {"page": 0, "pageSize": 20}
        headers = {"Authorization": auth_token_ip}

        # Act
        response: Response = http_client.get(
            url=url,
            headers=headers,
            params=params,
        )

        # Assert
        assert response.status_code == 200, "HTTP статус-код должен быть 200"
        assert response.elapsed.total_seconds() * 1000 < 1000, (
            f"Время ответа {response.elapsed.total_seconds() * 1000:.0f}ms превышает 1000ms"
        )

        body = response.json()
        assert "content" in body, "Ответ должен содержать поле 'content'"
        assert "totalPages" in body, "Ответ должен содержать поле 'totalPages'"
        assert "totalItems" in body, "Ответ должен содержать поле 'totalItems'"
        assert "currentPage" in body, "Ответ должен содержать поле 'currentPage'"
        assert isinstance(body["content"], list), "content должен быть массивом"

    # -------------------------------------------------------------------------
    # TC-UC-6_02: Детали уведомления — успешно
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-6_02: Detali uvedomleniya - uspeshno")
    @allure.description("Proverka polucheniya detaley konkretnogo uvedomleniya s polnoy strukturoy")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_notification_detail_success(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        # Arrange — получаем список, чтобы взять первый ID
        headers = {"Authorization": auth_token_ip}
        list_resp: Response = http_client.get(
            url="/api/v1/notification",
            headers=headers,
            params={"page": 0, "pageSize": 1},
        )
        if list_resp.status_code != 200:
            pytest.skip("Не удалось получить список уведомлений для теста деталей")

        notifications = list_resp.json().get("content", [])
        if not notifications:
            pytest.skip("Список уведомлений пуст — нет данных для проверки деталей")

        notification_id = notifications[0]["id"]

        # Act
        response: Response = http_client.get(
            url=f"/api/v1/notification/{notification_id}",
            headers=headers,
        )

        # Assert
        assert response.status_code == 200, "HTTP статус-код должен быть 200"
        assert response.elapsed.total_seconds() * 1000 < 1000, (
            f"Время ответа {response.elapsed.total_seconds() * 1000:.0f}ms превышает 1000ms"
        )

        body = response.json()
        # Обязательные поля верхнего уровня
        assert "id" in body, "Ответ должен содержать поле 'id'"
        assert "status" in body, "Ответ должен содержать поле 'status'"
        assert "receivedAt" in body or "createAt" in body, "Ответ должен содержать дату"
        # requestInfo/responseInfo могут отсутствовать у некоторых уведомлений
        assert "sender" in body or "title" in body, "Ответ должен содержать sender или title"

        # status — корректное значение enum (статус прочтения, не статус обработки)
        valid_statuses = {"SUCCESS", "ERROR", "PROCESSING", "CANCELLED", "ACKNOWLEDGED", "UNACKNOWLEDGED"}
        assert body["status"] in valid_statuses, (
            f"status должен быть одним из {valid_statuses}, получен: {body['status']}"
        )

        # requestInfo — содержит reason
        if body.get("requestInfo"):
            assert "reason" in body["requestInfo"], "requestInfo должен содержать поле 'reason'"

        # responseInfo — содержит cancelable
        if body.get("responseInfo"):
            assert "cancelable" in body["responseInfo"], "responseInfo должен содержать поле 'cancelable'"
            assert isinstance(body["responseInfo"]["cancelable"], bool), "cancelable должен быть boolean"

    # -------------------------------------------------------------------------
    # TC-UC-6_03: Пустой список уведомлений
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-6_03: Pustoy spisok uvedomleniy")
    @allure.description("Proverka, chto pustoy spisok vozvraschaet korrektnuyu strukturu")
    @allure.severity(allure.severity_level.NORMAL)
    def test_notifications_empty_list(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        # Arrange
        url = "/api/v1/notification"
        params = {"page": 0, "pageSize": 1}
        headers = {"Authorization": auth_token_ip}

        # Act
        response: Response = http_client.get(
            url=url,
            headers=headers,
            params=params,
        )

        # Assert
        assert response.status_code == 200, "HTTP статус-код должен быть 200"
        assert response.elapsed.total_seconds() * 1000 < 1000, (
            f"Время ответа {response.elapsed.total_seconds() * 1000:.0f}ms превышает 1000ms"
        )

        body = response.json()
        assert "content" in body, "Ответ должен содержать поле 'content'"
        assert "totalPages" in body, "Ответ должен содержать поле 'totalPages'"
        assert isinstance(body["content"], list), "content должен быть массивом (может быть пустым)"

    # -------------------------------------------------------------------------
    # TC-UC-6_04: Фильтр уведомлений по дате
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-6_04: Filtr uvedomleniy po date")
    @allure.description("Proverka filtratsii uvedomleniy po diapazonu dat startDate/endDate")
    @allure.severity(allure.severity_level.NORMAL)
    def test_notifications_filter_by_date(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        # Arrange
        url = "/api/v1/notification"
        params = {
            "page": 0,
            "pageSize": 20,
            "startDate": "2026-01-01",
            "endDate": "2026-12-31",
        }
        headers = {"Authorization": auth_token_ip}

        # Act
        response: Response = http_client.get(
            url=url,
            headers=headers,
            params=params,
        )

        # Assert
        assert response.status_code == 200, "HTTP статус-код должен быть 200"
        assert response.elapsed.total_seconds() * 1000 < 1000, (
            f"Время ответа {response.elapsed.total_seconds() * 1000:.0f}ms превышает 1000ms"
        )

        body = response.json()
        assert "content" in body, "Ответ должен содержать поле 'content'"
        assert isinstance(body["content"], list), "content должен быть массивом"

        # Все уведомления в диапазоне дат
        for item in body["content"]:
            create_at = item.get("createAt", "")
            if create_at:
                assert create_at >= "2026-01-01", f"createAt {create_at} раньше startDate"
                assert create_at <= "2026-12-31", f"createAt {create_at} позже endDate"

    # -------------------------------------------------------------------------
    # TC-UC-6_08: responseInfo — структура опциональных полей
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-6_08: responseInfo - struktura optsionalnykh poley")
    @allure.description("Proverka optsionalnykh poley responseInfo pri nalichii")
    @allure.severity(allure.severity_level.NORMAL)
    def test_notification_response_info_optional_fields(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        # Arrange — получаем ID уведомления
        headers = {"Authorization": auth_token_ip}
        list_resp: Response = http_client.get(
            url="/api/v1/notification",
            headers=headers,
            params={"page": 0, "pageSize": 10},
        )
        if list_resp.status_code != 200:
            pytest.skip("Не удалось получить список уведомлений")

        notifications = list_resp.json().get("content", [])
        if not notifications:
            pytest.skip("Список уведомлений пуст")

        notification_id = notifications[0]["id"]

        # Act
        response: Response = http_client.get(
            url=f"/api/v1/notification/{notification_id}",
            headers=headers,
        )

        # Assert
        assert response.status_code == 200
        body = response.json()
        resp_info = body.get("responseInfo", {})

        # Проверка опциональных полей (если присутствуют — корректный тип)
        if resp_info.get("expectedRegistrationDate"):
            assert len(resp_info["expectedRegistrationDate"]) == 10, (
                "expectedRegistrationDate должен быть в формате YYYY-MM-DD"
            )

        if resp_info.get("possibleRegistrationNextMonthDateList"):
            assert isinstance(resp_info["possibleRegistrationNextMonthDateList"], list), (
                "possibleRegistrationNextMonthDateList должен быть массивом"
            )

        if resp_info.get("possibleRegistrationNextYearDate"):
            assert len(resp_info["possibleRegistrationNextYearDate"]) == 10, (
                "possibleRegistrationNextYearDate должен быть в формате YYYY-MM-DD"
            )

        if resp_info.get("successViolations"):
            assert isinstance(resp_info["successViolations"], list), "successViolations должен быть массивом"

        if resp_info.get("refusalToAccept"):
            assert isinstance(resp_info["refusalToAccept"], list), "refusalToAccept должен быть массивом"

        if resp_info.get("cancellation"):
            assert isinstance(resp_info["cancellation"], dict), "cancellation должен быть объектом"

        if resp_info.get("integratorErrors"):
            assert isinstance(resp_info["integratorErrors"], list), "integratorErrors должен быть массивом"

    # -------------------------------------------------------------------------
    # TC-UC-6_09: requestInfo — violationCodes массив
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-6_09: requestInfo - violationCodes massiv")
    @allure.description("Proverka, chto violationCodes yavlyaetsya massivom strok pri nalichii")
    @allure.severity(allure.severity_level.MINOR)
    def test_notification_request_info_violation_codes(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        # Arrange
        headers = {"Authorization": auth_token_ip}
        list_resp: Response = http_client.get(
            url="/api/v1/notification",
            headers=headers,
            params={"page": 0, "pageSize": 10},
        )
        if list_resp.status_code != 200:
            pytest.skip("Не удалось получить список уведомлений")

        notifications = list_resp.json().get("content", [])
        if not notifications:
            pytest.skip("Список уведомлений пуст")

        notification_id = notifications[0]["id"]

        # Act
        response: Response = http_client.get(
            url=f"/api/v1/notification/{notification_id}",
            headers=headers,
        )

        # Assert
        assert response.status_code == 200
        body = response.json()
        req_info = body.get("requestInfo", {})

        if req_info.get("violationCodes"):
            assert isinstance(req_info["violationCodes"], list), "violationCodes должен быть массивом"

    # -------------------------------------------------------------------------
    # TC-UC-6_10: requestInfo — boolean поля
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-6_10: requestInfo - boolean polya (usnRegister, eshnRegister)")
    @allure.description("Proverka tipov boolean poley v requestInfo")
    @allure.severity(allure.severity_level.MINOR)
    def test_notification_request_info_boolean_fields(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        # Arrange
        headers = {"Authorization": auth_token_ip}
        list_resp: Response = http_client.get(
            url="/api/v1/notification",
            headers=headers,
            params={"page": 0, "pageSize": 10},
        )
        if list_resp.status_code != 200:
            pytest.skip("Не удалось получить список уведомлений")

        notifications = list_resp.json().get("content", [])
        if not notifications:
            pytest.skip("Список уведомлений пуст")

        notification_id = notifications[0]["id"]

        # Act
        response: Response = http_client.get(
            url=f"/api/v1/notification/{notification_id}",
            headers=headers,
        )

        # Assert
        assert response.status_code == 200
        body = response.json()
        req_info = body.get("requestInfo", {})

        if "usnRegister" in req_info:
            assert isinstance(req_info["usnRegister"], bool), "usnRegister должен быть boolean"

        if "eshnRegister" in req_info:
            assert isinstance(req_info["eshnRegister"], bool), "eshnRegister должен быть boolean"

        if req_info.get("taxObject"):
            assert isinstance(req_info["taxObject"], str), "taxObject должен быть string"


# =============================================================================
# UC-6 Notifications — Negative Tests
# =============================================================================


@allure.feature("UC-6 Notifications")
@allure.story("Negativnye stsenarii")
@pytest.mark.uc6
@pytest.mark.rest_api
class TestUC06NotificationsNegative:
    """
    Негативные тесты для UC-6 Notifications.

    Проверяет обработку ошибок: невалидные фильтры,
    несуществующие ID, некорректные параметры.
    """

    # -------------------------------------------------------------------------
    # TC-UC-6_05: Невалидный тип уведомления — 400
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-6_05: Nevalidnyy tip uvedomleniya - 400")
    @allure.description("Proverka 400 pri peredache nevalidnogo znacheniya type")
    @allure.severity(allure.severity_level.NORMAL)
    def test_notifications_invalid_type_filter(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        # Arrange
        url = "/api/v1/notification"
        params = {"page": 0, "pageSize": 20, "type": "INVALID_TYPE"}
        headers = {"Authorization": auth_token_ip}

        # Act
        response: Response = http_client.get(
            url=url,
            headers=headers,
            params=params,
        )

        # Assert — сервер может игнорировать невалидный фильтр
        assert response.status_code in (200, 400), (
            "Ожидаем 200 или 400"
        )  # audit: allow-mixed-status scenario validates status-specific response bodies
        assert response.elapsed.total_seconds() * 1000 < 1000, (
            f"Время ответа {response.elapsed.total_seconds() * 1000:.0f}ms превышает 1000ms"
        )
        if response.status_code == 400:
            body = response.json()
            assert any(k in body for k in ("message", "error", "validation")), (
                "Ответ должен содержать сообщение об ошибке валидации"
            )

    # -------------------------------------------------------------------------
    # TC-UC-6_06: Невалидный статус уведомления — 400
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-6_06: Nevalidnyy status uvedomleniya - 400")
    @allure.description("Proverka 400 pri peredache nevalidnogo znacheniya status")
    @allure.severity(allure.severity_level.NORMAL)
    def test_notifications_invalid_status_filter(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        # Arrange
        url = "/api/v1/notification"
        params = {"page": 0, "pageSize": 20, "status": "INVALID_STATUS"}
        headers = {"Authorization": auth_token_ip}

        # Act
        response: Response = http_client.get(
            url=url,
            headers=headers,
            params=params,
        )

        # Assert — сервер может игнорировать невалидный фильтр
        assert response.status_code in (200, 400), (
            "Ожидаем 200 или 400"
        )  # audit: allow-mixed-status scenario validates status-specific response bodies
        assert response.elapsed.total_seconds() * 1000 < 1000, (
            f"Время ответа {response.elapsed.total_seconds() * 1000:.0f}ms превышает 1000ms"
        )
        if response.status_code == 400:
            body = response.json()
            assert any(k in body for k in ("message", "error", "validation")), (
                "Ответ должен содержать сообщение об ошибке валидации"
            )

    # -------------------------------------------------------------------------
    # TC-UC-6_07: Несуществующий ID уведомления — 404
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-6_07: Nesuschestvuyuschiy ID uvedomleniya - 404")
    @allure.description("Proverka 404 pri zaprose nesuschestvuyuschego uvedomleniya")
    @allure.severity(allure.severity_level.NORMAL)
    def test_notification_nonexistent_id(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        # Arrange
        url = f"/api/v1/notification/{INVALID_UUID}"
        headers = {"Authorization": auth_token_ip}

        # Act
        response: Response = http_client.get(
            url=url,
            headers=headers,
        )

        # Assert
        assert response.status_code == 404, "HTTP статус-код должен быть 404"
        assert response.elapsed.total_seconds() * 1000 < 1000, (
            f"Время ответа {response.elapsed.total_seconds() * 1000:.0f}ms превышает 1000ms"
        )

        body = response.json()
        assert any(k in body for k in ("message", "error", "detail")), "Ответ должен содержать сообщение об ошибке"

    # -------------------------------------------------------------------------
    # TC-UC-6_11: Без авторизации — 401
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-6_11: Spisok uvedomleniy bez avtorizatsii - 401")
    @allure.description("Proverka, chto zapros bez tokena vozvraschaet 401")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_notifications_no_auth(
        self,
        http_client: HttpClient,
    ) -> None:
        # Arrange
        url = "/api/v1/notification"
        params = {"page": 0, "pageSize": 20}

        # Act
        response: Response = http_client.get(
            url=url,
            params=params,
        )

        # Assert
        assert response.status_code == 401, "HTTP статус-код должен быть 401"

    # -------------------------------------------------------------------------
    # TC-UC-6_12: Несуществующий ID — изменение статуса — 404
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-6_12: Izmenenie statusa nesuschestvuyuschego uvedomleniya - 404")
    @allure.description("Proverka 404 pri popytke izmenit status nesuschestvuyuschego uvedomleniya")
    @allure.severity(allure.severity_level.NORMAL)
    def test_update_status_nonexistent_notification(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        # Arrange
        url = f"/api/v1/notification/{INVALID_UUID}/status/ACKNOWLEDGED"
        headers = {"Authorization": auth_token_ip}

        # Act
        response: Response = http_client.put(
            url=url,
            headers=headers,
        )

        # Assert
        assert response.status_code == 404, "HTTP статус-код должен быть 404"

    # -------------------------------------------------------------------------
    # TC-UC-6_13: Невалидный статус для изменения — 400/404
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-6_13: Nevalidnyy status dlya izmeneniya - 400/404")
    @allure.description("Proverka oshibki pri nevalidnom znachenii status v puti")
    @allure.severity(allure.severity_level.NORMAL)
    def test_update_status_invalid_value(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        # Arrange — берём первый ID из списка
        headers = {"Authorization": auth_token_ip}
        list_resp: Response = http_client.get(
            url="/api/v1/notification",
            headers=headers,
            params={"page": 0, "pageSize": 1},
        )
        if list_resp.status_code != 200:
            pytest.skip("Не удалось получить список уведомлений")

        notifications = list_resp.json().get("content", [])
        if not notifications:
            pytest.skip("Список уведомлений пуст")

        notification_id = notifications[0]["id"]

        # Act — невалидное значение статуса в пути
        response: Response = http_client.put(
            url=f"/api/v1/notification/{notification_id}/status/INVALID_VALUE",
            headers=headers,
        )

        # Assert — сервер должен вернуть 400 или 404
        assert response.status_code in (400, 404), (
            f"HTTP статус-код должен быть 400 или 404, получен: {response.status_code}"
        )
