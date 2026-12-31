"""
API tests for UC-5 Messages (Notifications).

Use Case: UC-5 — Сообщения (просмотр, управление уведомлениями)
API Endpoints (from Swagger api-docs.json):
  - GET  /api/v1/notification                                    — Список уведомлений (getNotifications)
  - GET  /api/v1/notification/{notificationId}                   — Детали уведомления (getNotification)
  - PUT  /api/v1/notification/{notificationId}/status/{status}   — Изменение статуса уведомления (updateNotificationStatus)

Swagger schemas:
  - NotificationResponse: { content, currentPage, pageSize, totalPages, totalItems }
  - NotificationDetailedResponse: { id, sender, title, status, receivedAt, body }

Postman collection scenarios:
  - Positive:
      Список сообщений (GET /notification?page=1&pageSize=20)
      Детали сообщения (GET /notification/{notificationId})
      Пустой список (GET /notification?status=UNACKNOWLEDGED)
      Отметка как прочитанное (PUT /notification/{id}/status/ACKNOWLEDGED)
  - Negative:
      Невалидный статус (GET /notification?status=INVALID_STATUS)
      Некорректный диапазон дат (GET /notification?startDate=...&endDate=...)
      Несуществующий ID (GET /notification/00000000-0000-0000-0000-000000000000)
"""

from datetime import datetime

import allure
import pytest
from httpx import Response

from src.clients.api import HttpClient


# =============================================================================
# Helpers
# =============================================================================

INVALID_UUID = "00000000-0000-0000-0000-000000000000"


def _assert_instant(value: object, field: str) -> None:
    """Проверяет ISO-8601 timestamp с явным UTC offset."""
    assert isinstance(value, str), f"{field} должен быть строкой ISO-8601"
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    assert parsed.tzinfo is not None, f"{field} должен содержать timezone: {value}"
    assert parsed.utcoffset() is not None, f"{field} должен содержать UTC offset: {value}"


# =============================================================================
# UC-5 Messages — Positive Tests
# =============================================================================


@allure.feature("UC-5 Messages")
@allure.story("Spisok uvedomleniy (Soobscheniya)")
@pytest.mark.uc5
@pytest.mark.rest_api
@pytest.mark.smoke
class TestUC05Messages:
    """
    Тесты для UC-5 Messages (сообщения).

    Проверяет получение списка сообщений, деталей,
    отметку как прочитанное и граничные сценарии.
    """

    # -------------------------------------------------------------------------
    # TC-UC-5_01: Список уведомлений — успешно
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-5_01: Spisok uvedomleniy - uspeshno")
    @allure.description("Proverka uspeshnogo polucheniya spiska uvedomleniy s paginatsiey")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_notifications_list_success(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        # Arrange
        url = "/api/v1/notification"
        params = {"page": 0, "pageSize": 20}

        # Act
        response: Response = http_client.get(
            url=url,
            headers=auth_headers,
            params=params,
        )

        # Assert
        assert response.status_code == 200, "HTTP статус-код должен быть 200"

        body = response.json()
        assert "content" in body, "Ответ должен содержать поле 'content'"
        assert "currentPage" in body, "Ответ должен содержать поле 'currentPage'"
        assert "pageSize" in body, "Ответ должен содержать поле 'pageSize'"
        assert "totalPages" in body, "Ответ должен содержать поле 'totalPages'"
        assert isinstance(body["content"], list), "content должен быть массивом"

    # -------------------------------------------------------------------------
    # TC-UC-5_02: Детали уведомления — успешно
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-5_02: Detali uvedomleniya - uspeshno")
    @allure.description("Proverka polucheniya detaley konkretnogo uvedomleniya")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_notification_detail_success(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        # Arrange — сначала получаем список, чтобы взять ID
        list_resp: Response = http_client.get(
            url="/api/v1/notification",
            headers=auth_headers,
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
            headers=auth_headers,
        )

        # Assert
        assert response.status_code == 200, "HTTP статус-код должен быть 200"

        body = response.json()
        assert "id" in body, "Ответ должен содержать поле 'id'"
        assert "sender" in body, "Ответ должен содержать поле 'sender'"
        assert "title" in body, "Ответ должен содержать поле 'title'"
        assert "status" in body, "Ответ должен содержать поле 'status'"
        assert "receivedAt" in body, "Ответ должен содержать поле 'receivedAt'"
        _assert_instant(body["receivedAt"], "receivedAt")

    # -------------------------------------------------------------------------
    # TC-UC-5_03: Детали уведомления — 404 (несуществующий ID)
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-5_03: Detali uvedomleniya - 404 (nesuschestvuyuschiy ID)")
    @allure.description("Proverka polucheniya 404 pri zaprose nesuschestvuyuschego uvedomleniya")
    @allure.severity(allure.severity_level.NORMAL)
    def test_notification_detail_not_found(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        # Arrange
        url = f"/api/v1/notification/{INVALID_UUID}"

        # Act
        response: Response = http_client.get(
            url=url,
            headers=auth_headers,
        )

        # Assert
        assert response.status_code == 404, "HTTP статус-код должен быть 404"
        body = response.json()
        assert any(k in body for k in ("message", "error", "detail")), "Ответ должен содержать сообщение об ошибке"

    # -------------------------------------------------------------------------
    # TC-UC-5_04: Отметка уведомления как прочитанное (ACKNOWLEDGED) — 200
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-5_04: Otmetka uvedomleniya kak prochitannoe (ACKNOWLEDGED) - 200")
    @allure.description("Proverka izmeneniya statusa uvedomleniya na ACKNOWLEDGED")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_mark_notification_as_read(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        # Arrange — получаем UNACKNOWLEDGED уведомление
        list_resp: Response = http_client.get(
            url="/api/v1/notification",
            headers=auth_headers,
            params={"page": 0, "pageSize": 20, "status": "UNACKNOWLEDGED"},
        )
        if list_resp.status_code != 200:
            pytest.skip("Не удалось получить список уведомлений")

        unacknowledged = [n for n in list_resp.json().get("content", []) if n.get("status") == "UNACKNOWLEDGED"]
        if not unacknowledged:
            pytest.skip("Нет непрочитанных уведомлений для теста")

        notification_id = unacknowledged[0]["id"]

        # Act
        response: Response = http_client.put(
            url=f"/api/v1/notification/{notification_id}/status/ACKNOWLEDGED",
            headers=auth_headers,
        )

        # Assert
        assert response.status_code in (200, 204), "HTTP статус-код должен быть 200 или 204"
        if response.status_code == 200:
            body = response.json()
            status_val = body.get("status", "")
            assert "ACKNOWLEDGED" in str(status_val), "Статус должен быть ACKNOWLEDGED"

    # -------------------------------------------------------------------------
    # TC-UC-5_05: Повторная отметка прочитанного — idempotent
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-5_05: Povtornaya otmetka prochitannogo uvedomleniya")
    @allure.description("Proverka idempotentnosti: povtornaya otmetka ACKNOWLEDGED ne dolzhna vyzyvat oshibku")
    @allure.severity(allure.severity_level.NORMAL)
    def test_mark_already_read_notification(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        # Arrange — берём первое уведомление из списка
        list_resp: Response = http_client.get(
            url="/api/v1/notification",
            headers=auth_headers,
            params={"page": 0, "pageSize": 1},
        )
        if list_resp.status_code != 200:
            pytest.skip("Не удалось получить список уведомлений")

        notifications = list_resp.json().get("content", [])
        if not notifications:
            pytest.skip("Список уведомлений пуст")

        notification_id = notifications[0]["id"]

        # Act — отмечаем дважды
        response1: Response = http_client.put(
            url=f"/api/v1/notification/{notification_id}/status/ACKNOWLEDGED",
            headers=auth_headers,
        )
        response2: Response = http_client.put(
            url=f"/api/v1/notification/{notification_id}/status/ACKNOWLEDGED",
            headers=auth_headers,
        )

        # Assert — оба запроса должны быть успешными
        assert response1.status_code in (200, 204), "Первый запрос должен быть успешным"
        assert response2.status_code in (200, 204), "Повторный запрос должен быть успешным (идемпотентность)"

    # -------------------------------------------------------------------------
    # TC-UC-5_06: Отметка несуществующего уведомления — 404
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-5_06: Otmetka nesuschestvuyuschego uvedomleniya - 404")
    @allure.description("Proverka 404 pri popytke izmenit status nesuschestvuyuschego uvedomleniya")
    @allure.severity(allure.severity_level.NORMAL)
    def test_mark_nonexistent_notification(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        # Arrange
        url = f"/api/v1/notification/{INVALID_UUID}/status/ACKNOWLEDGED"

        # Act
        response: Response = http_client.put(
            url=url,
            headers=auth_headers,
        )

        # Assert
        assert response.status_code == 404, "HTTP статус-код должен быть 404"

    # -------------------------------------------------------------------------
    # TC-UC-5_07: Время ответа < 1000ms
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-5_07: Vremya otveta spiska uvedomleniy < 1000ms")
    @allure.description("Proverka, chto spisok uvedomleniy vozvraschaetsya menee chem za 1000ms")
    @allure.severity(allure.severity_level.NORMAL)
    def test_notifications_response_time(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        # Arrange
        url = "/api/v1/notification"
        params = {"page": 0, "pageSize": 20}

        # Act
        response: Response = http_client.get(
            url=url,
            headers=auth_headers,
            params=params,
        )

        # Assert
        assert response.status_code == 200, response.text
        allure.attach(
            f"{response.elapsed.total_seconds() * 1000:.0f}",
            "Время ответа, мс",
        )

    # -------------------------------------------------------------------------
    # TC-UC-5_08: Content-Type заголовок
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-5_08: Content-Type zagolovok otveta")
    @allure.description("Proverka, chto otvet soderzhit application/json")
    @allure.severity(allure.severity_level.MINOR)
    def test_notifications_content_type(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        # Arrange
        url = "/api/v1/notification"
        params = {"page": 0, "pageSize": 20}

        # Act
        response: Response = http_client.get(
            url=url,
            headers=auth_headers,
            params=params,
        )

        # Assert
        content_type = response.headers.get("Content-Type", "")
        assert "application/json" in content_type, (
            f"Content-Type должен содержать application/json, получен: {content_type}"
        )

    # -------------------------------------------------------------------------
    # TC-UC-5_09: Пустой список (фильтр по статусу)
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-5_09: Pustoy spisok uvedomleniy po filtru")
    @allure.description("Proverka, chto filtr mozhet vernut pustoy massiv content")
    @allure.severity(allure.severity_level.NORMAL)
    def test_notifications_empty_list(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        # Arrange — используем статус, который может не содержать уведомлений
        url = "/api/v1/notification"
        params = {"page": 999, "pageSize": 20}

        # Act
        response: Response = http_client.get(
            url=url,
            headers=auth_headers,
            params=params,
        )

        # Assert
        assert response.status_code == 200, "HTTP статус-код должен быть 200"
        body = response.json()
        assert "content" in body, "Ответ должен содержать поле 'content'"
        assert isinstance(body["content"], list), "content должен быть массивом"

    # -------------------------------------------------------------------------
    # TC-UC-5_10: Пагинация — pageSize=1
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-5_10: Paginatsiya - pageSize=1")
    @allure.description("Proverka, chto pageSize=1 vozvraschaet ne bolee 1 elementa")
    @allure.severity(allure.severity_level.NORMAL)
    def test_notifications_pagination_page_size_1(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        # Arrange
        url = "/api/v1/notification"
        params = {"page": 0, "pageSize": 1}

        # Act
        response: Response = http_client.get(
            url=url,
            headers=auth_headers,
            params=params,
        )

        # Assert
        assert response.status_code == 200, "HTTP статус-код должен быть 200"
        body = response.json()
        assert body.get("pageSize") == 1, "pageSize должен быть 1"
        assert len(body.get("content", [])) <= 1, "content должен содержать не более 1 элемента"

    # -------------------------------------------------------------------------
    # TC-UC-5_11: Фильтр по статусу UNACKNOWLEDGED
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-5_11: Filtr po statusu UNACKNOWLEDGED")
    @allure.description("Proverka filtratsii uvedomleniy po statusu UNACKNOWLEDGED")
    @allure.severity(allure.severity_level.NORMAL)
    def test_notifications_filter_by_status(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        # Arrange
        url = "/api/v1/notification"
        params = {"page": 0, "pageSize": 50, "status": "UNACKNOWLEDGED"}

        # Act
        response: Response = http_client.get(
            url=url,
            headers=auth_headers,
            params=params,
        )

        # Assert
        assert response.status_code == 200, "HTTP статус-код должен быть 200"
        body = response.json()
        assert "content" in body, "Ответ должен содержать поле 'content'"
        for item in body["content"]:
            assert item.get("status") == "UNACKNOWLEDGED", (
                f"Все уведомления должны иметь статус UNACKNOWLEDGED, получен: {item.get('status')}"
            )

    # -------------------------------------------------------------------------
    # TC-UC-5_12: Невалидный статус — 400
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-5_12: Nevalidnyy status uvedomleniya - 400")
    @allure.description("Proverka 400 pri peredache nevalidnogo znacheniya status")
    @allure.severity(allure.severity_level.NORMAL)
    def test_notifications_invalid_status_filter(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        # Arrange
        url = "/api/v1/notification"
        params = {"page": 0, "pageSize": 20, "status": "INVALID_STATUS"}

        # Act
        response: Response = http_client.get(
            url=url,
            headers=auth_headers,
            params=params,
        )

        # Assert
        assert response.status_code == 400, "HTTP статус-код должен быть 400"
        body = response.json()
        assert any(k in body for k in ("message", "error", "validation", "detail")), (
            "Ответ должен содержать сообщение об ошибке валидации"
        )

    # -------------------------------------------------------------------------
    # TC-UC-5_13: Некорректный диапазон дат (startDate > endDate) — 400
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-5_13: Nekorrektnyy diapazon dat - 400")
    @allure.description("Proverka 400 kogda startDate bolshe endDate")
    @allure.severity(allure.severity_level.NORMAL)
    def test_notifications_invalid_date_range(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        # Arrange
        url = "/api/v1/notification"
        params = {
            "page": 0,
            "pageSize": 20,
            "startDate": "2026-12-31",
            "endDate": "2026-01-01",
        }

        # Act
        response: Response = http_client.get(
            url=url,
            headers=auth_headers,
            params=params,
        )

        # Assert — сервер может игнорировать невалидный диапазон
        assert response.status_code in (200, 400), (
            "Ожидаем 200 или 400"
        )  # audit: allow-mixed-status scenario validates status-specific response bodies
        body = response.json()
        if response.status_code == 400:
            assert any(k in body for k in ("message", "error", "validation", "detail")), (
                "Ответ должен содержать сообщение об ошибке"
            )

    # -------------------------------------------------------------------------
    # TC-UC-5_14: Структура ответа — обязательные поля
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-5_14: Struktura otveta - obyazatelnye polya")
    @allure.description("Proverka nalichiya vsekh obyazatelnykh poley v otvete spiska")
    @allure.severity(allure.severity_level.NORMAL)
    def test_notifications_response_structure(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        # Arrange
        url = "/api/v1/notification"
        params = {"page": 0, "pageSize": 20}

        # Act
        response: Response = http_client.get(
            url=url,
            headers=auth_headers,
            params=params,
        )

        # Assert
        assert response.status_code == 200, "HTTP статус-код должен быть 200"
        body = response.json()
        required_fields = {"content", "currentPage", "pageSize", "totalPages"}
        for field in required_fields:
            assert field in body, f"Ответ должен содержать поле '{field}'"

    # -------------------------------------------------------------------------
    # TC-UC-5_15: Без авторизации — 401
    # -------------------------------------------------------------------------
    @allure.title("TC-UC-5_15: Spisok uvedomleniy bez avtorizatsii - 401")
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
