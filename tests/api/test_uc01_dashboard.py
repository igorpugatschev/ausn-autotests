"""
API tests for UC-1 Dashboard.

Use Case: UC-1 — Просмотр дашборда (Главная страница)
API Endpoint: GET /api/v1/operation/recent
"""

import allure
import pytest
from httpx import Response

from src.clients.api import HttpClient
from src.models.api.operation import OperationRecentResponse


@allure.feature("UC-1 Dashboard")
@allure.story("Prosmotr dashborda")
@pytest.mark.uc1
@pytest.mark.rest_api
@pytest.mark.smoke
class TestUC01Dashboard:
    """
    Тесты для UC-1 Dashboard.

    Проверяет успешную загрузку дашборда с последними операциями.
    """

    @allure.title("TC-UC-1_01: Uspeshnaya zagruzka dashborda")
    @allure.description("Proverka uspeshnogo polucheniya spiska poslednikh operatsiy")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_dashboard_success(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        """
        TC-UC-1_01: Успешная загрузка дашборда.

        Args:
            http_client: HTTP клиент для запросов.
            auth_headers: Заголовки авторизации.
        """
        # Arrange
        url = "/api/v1/operation/recent"
        params = {"page": 0, "pageSize": 10}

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
        assert "totalItems" in body, "Ответ должен содержать поле 'totalItems'"
        assert "totalPages" in body, "Ответ должен содержать поле 'totalPages'"
        assert isinstance(body["content"], list), "content должен быть массивом"

        # Валидация через Pydantic модель
        model = OperationRecentResponse(**body)
        assert model.currentPage == 0, "Номер страницы должен быть 0"
        assert model.pageSize == 10, "Размер страницы должен быть 10"

    @allure.title("TC-UC-1_02: Dashbord bez operatsiy")
    @allure.description("Proverka dashborda dlya NP bez operatsiy")
    @allure.severity(allure.severity_level.NORMAL)
    def test_dashboard_no_operations(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        """
        TC-UC-1_02: Дашборд без операций.

        Args:
            http_client: HTTP клиент для запросов.
            auth_headers: Заголовки авторизации.
        """
        # Arrange
        url = "/api/v1/operation/recent"
        params = {"page": 0, "pageSize": 10}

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
        # content может быть пустым для нового НП
        assert isinstance(body["content"], list), "content должен быть массивом"

    @allure.title("TC-UC-1_03: Dashbord bez avtorizatsii")
    @allure.description("Proverka oshibki pri otsutstvii avtorizatsii")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_dashboard_no_auth(
        self,
        http_client: HttpClient,
    ) -> None:
        """
        TC-UC-1_03: Дашборд без авторизации (401).

        Args:
            http_client: HTTP клиент для запросов.
        """
        # Arrange
        url = "/api/v1/operation/recent"
        params = {"page": 0, "pageSize": 10}

        # Act
        response: Response = http_client.get(
            url=url,
            params=params,
            # Без auth_headers
        )

        # Assert
        assert response.status_code == 401, "HTTP статус-код должен быть 401"

    @allure.title("TC-UC-1_04: Validatsiya paginatsii")
    @allure.description("Proverka raboty paginatsii na dashborde")
    @allure.severity(allure.severity_level.NORMAL)
    def test_dashboard_pagination(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        """
        TC-UC-1_04: Валидация пагинации.

        Args:
            http_client: HTTP клиент для запросов.
            auth_headers: Заголовки авторизации.
        """
        # Arrange
        url = "/api/v1/operation/recent"

        # Act: Страница 1
        response_page1: Response = http_client.get(
            url=url,
            headers=auth_headers,
            params={"page": 0, "pageSize": 5},
        )

        # Act: Страница 2
        response_page2: Response = http_client.get(
            url=url,
            headers=auth_headers,
            params={"page": 1, "pageSize": 5},
        )

        # Assert
        assert response_page1.status_code == 200
        assert response_page2.status_code == 200

        body1 = response_page1.json()
        body2 = response_page2.json()

        assert body1["currentPage"] == 0, "Первая страница должна быть 0"
        assert body2["currentPage"] == 1, "Вторая страница должна быть 1"
        assert body1["pageSize"] == 5, "Размер страницы должен быть 5"
        assert body2["pageSize"] == 5, "Размер страницы должен быть 5"

    @allure.title("TC-UC-1_05: JSON Schema validatsiya")
    @allure.description("Proverka sootvetstviya otveta JSON skheme")
    @allure.severity(allure.severity_level.NORMAL)
    def test_dashboard_json_schema(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        """
        TC-UC-1_05: JSON Schema валидация.

        Args:
            http_client: HTTP клиент для запросов.
            auth_headers: Заголовки авторизации.
        """
        # Arrange
        url = "/api/v1/operation/recent"
        params = {"page": 0, "pageSize": 10}

        # Act
        response: Response = http_client.get(
            url=url,
            headers=auth_headers,
            params=params,
        )

        # Assert
        assert response.status_code == 200

        body = response.json()

        # Проверка обязательных полей
        required_fields = ["content", "currentPage", "pageSize", "totalItems", "totalPages"]
        for field in required_fields:
            assert field in body, f"Ответ должен содержать поле '{field}'"

        # Проверка типов данных
        assert isinstance(body["content"], list), "content должен быть массивом"
        assert isinstance(body["currentPage"], int), "currentPage должен быть int"
        assert isinstance(body["pageSize"], int), "pageSize должен быть int"
        assert isinstance(body["totalItems"], int), "totalItems должен быть int"
        assert isinstance(body["totalPages"], int), "totalPages должен быть int"
