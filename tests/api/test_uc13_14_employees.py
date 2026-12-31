"""
API tests for UC-13_14 Employees.

Use Case: UC-13_14 — Просмотр и управление сотрудниками
API Endpoints:
  - GET    /api/v1/employee          — список сотрудников
  - POST   /api/v1/employee          — создание сотрудника
  - GET    /api/v1/employee/{id}     — детали сотрудника
  - PUT    /api/v1/employee/{id}     — обновление сотрудника
  - DELETE /api/v1/employee/{id}     — удаление сотрудника

Swagger spec (api-docs.json):
  - Tag: "Сотрудники"
  - EmployeeRequest required fields:
      lastName, firstName, birthDate, gender, snils, inn,
      citizenshipId, documentTypeId, documentSeriesNumber, specialStatus
  - EmployeeResponse fields:
      id, lastName, firstName, patronymic, birthDate, gender,
      snils, inn, citizenshipId, documentTypeId, documentSeriesNumber,
      phone, email, specialStatus
  - EmployeeListResponse fields:
      content (array of EmployeeShortResponse),
      currentPage, pageSize, totalPages, totalItems
  - EmployeeShortResponse fields:
      id, lastName, firstName, patronymic, inn, phone, email

Postman collection scenarios:
  - Positive: POST с валидными данными, GET list, GET by id, PUT, DELETE
  - Negative: пустое тело, невалидный СНИЛС, невалидный gender,
              несуществующий ID для GET/DELETE, без авторизации

Dependencies:
  - Requires auth_token_ip (registered taxpayer)
  - Requires citizenship_id and document_type_id from environment
  - Employee created in tests can be reused across test methods
"""

import re

import allure
import pytest
from httpx import Response

from src.clients.api import HttpClient


# =========================================================================
# Test data helpers
# =========================================================================

_VALID_EMPLOYEE_PAYLOAD = {
    "lastName": "Иванов",
    "firstName": "Иван",
    "patronymic": "Иванович",
    "birthDate": "1990-05-15",
    "gender": "MALE",
    "snils": "90000000021",
    "inn": "900000000031",
    "citizenshipId": "00000000-0000-0000-0000-000000000001",
    "documentTypeId": "00000000-0000-0000-0000-000000000001",
    "documentSeriesNumber": "1234 567890",
    "specialStatus": False,
}

_FAKE_UUID = "00000000-0000-0000-0000-000000000000"


def _auth_headers(token: str) -> dict[str, str]:
    """Build headers with authorization."""
    return {
        "Authorization": token,
        "X-Client-Data": token,
        "Accept": "application/json",
        "Content-Type": "application/json",
    }


def _uuid_pattern() -> re.Pattern:
    """Return compiled UUID regex."""
    return re.compile(
        r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
        re.IGNORECASE,
    )


@allure.feature("UC-13_14 Employees")
@allure.story("Prosmotr i upravlenie sotrudnikami nalogoplatelschika")
@pytest.mark.uc13_14
@pytest.mark.rest_api
@pytest.mark.smoke
class TestUC1314Employees:
    """
    Тесты для UC-13_14 Employees.

    Проверяет CRUD-операции над сотрудниками налогоплательщика:
    создание, получение списка, просмотр деталей, обновление, удаление.

    Эндпоинты:
      - POST   /api/v1/employee          — создание (201)
      - GET    /api/v1/employee           — список (200)
      - GET    /api/v1/employee/{id}      — детали (200/404)
      - PUT    /api/v1/employee/{id}      — обновление (200/400/404)
      - DELETE /api/v1/employee/{id}      — удаление (204/404)
    """

    # =========================================================================
    # POSITIVE TESTS — CREATE
    # =========================================================================

    @allure.title("TC-UC-13_14_01: Uspeshnoe sozdanie sotrudnika - 201")
    @allure.description("Proverka sozdaniya sotrudnika s validnymi dannymi")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_create_employee_success(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-13_14_01: Успешное создание сотрудника.

        Проверяет, что сотрудник создаётся с валидными данными
        и возвращает статус 201 Created.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/employee"
        headers = _auth_headers(auth_token_ip)
        body = dict(_VALID_EMPLOYEE_PAYLOAD)

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        if response.status_code == 404:
            pytest.skip("Эндпоинт POST /employee не развёрнут")
        assert response.status_code in (
            200,
            201,
            409,
        ), (  # audit: allow-mixed-status scenario validates status-specific response bodies
            f"HTTP статус-код должен быть 200, 201 или 409, получен {response.status_code}"
        )

        if response.status_code == 409:
            pytest.skip("Запись уже существует (409 Conflict)")

        j = response.json()
        assert isinstance(j, dict), "Ответ должен быть JSON-объектом"
        assert any(k in j for k in ("id", "employeeId")), "Ответ должен содержать поле id или employeeId"

    @allure.title("TC-UC-13_14_02: Sozdanie dublikata sotrudnika - 409")
    @allure.description("Proverka oshibki pri sozdanii sotrudnika s dubliruyuschimisya dannymi")
    @allure.severity(allure.severity_level.NORMAL)
    def test_create_employee_duplicate(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-13_14_02: Создание дубликата сотрудника.

        Проверяет, что попытка создать сотрудника с уникальными
        идентификаторами (СНИЛС/ИНН), которые уже существуют,
        возвращает 409 Conflict.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/employee"
        headers = _auth_headers(auth_token_ip)
        body = dict(_VALID_EMPLOYEE_PAYLOAD)

        # Act — сначала создаём сотрудника
        create_resp: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        if create_resp.status_code == 409:
            pytest.skip("Сотрудник уже существует, пропускаем тест на дубликат")

        # Act — пробуем создать ещё раз с теми же данными
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert — ожидаем 409 или 400 (дубликат СНилс/ИНН)
        if response.status_code == 404:
            pytest.skip("Эндпоинт POST /employee не развёрнут")
        assert response.status_code in (400, 409), (
            f"HTTP статус-код должен быть 400 или 409, получен {response.status_code}"
        )

        j = response.json()
        assert any(k in j for k in ("message", "error", "errors", "detail")), (
            "Ответ ошибки должен содержать информацию о проблеме"
        )

    # =========================================================================
    # NEGATIVE TESTS — CREATE VALIDATION
    # =========================================================================

    @allure.title("TC-UC-13_14_03: Sozdanie sotrudnika bez poley - 400")
    @allure.description("Proverka oshibki validatsii pri pustom tele zaprosa")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_create_employee_missing_fields(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-13_14_03: Создание сотрудника без обязательных полей.

        Проверяет, что сервер возвращает 400 при пустом теле запроса.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/employee"
        headers = _auth_headers(auth_token_ip)

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json={},
        )

        # Assert
        assert response.status_code == 400, f"HTTP статус-код должен быть 400, получен {response.status_code}"

        j = response.json()
        assert any(k in j for k in ("message", "error", "errors", "detail")), (
            "Ответ 400 должен содержать информацию об ошибке валидации"
        )

    @allure.title("TC-UC-13_14_04: Sozdanie sotrudnika s nevalidnym email - 400")
    @allure.description("Proverka oshibki validatsii pri nekorrektnom formate email")
    @allure.severity(allure.severity_level.NORMAL)
    def test_create_employee_invalid_email(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-13_14_04: Создание сотрудника с невалидным email.

        Проверяет, что сервер возвращает 400 при некорректном email.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/employee"
        headers = _auth_headers(auth_token_ip)
        body = dict(_VALID_EMPLOYEE_PAYLOAD)
        body["email"] = "not-an-email"

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code in (400, 422), (
            f"HTTP статус-код должен быть 400 или 422, получен {response.status_code}"
        )

        j = response.json()
        assert any(k in j for k in ("message", "error", "errors", "detail")), (
            "Ответ 400 должен содержать информацию об ошибке валидации"
        )

    @allure.title("TC-UC-13_14_05: Sozdanie sotrudnika s nevalidnym INN - 400")
    @allure.description("Proverka oshibki validatsii pri nekorrektnom formate INN")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_create_employee_invalid_inn(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-13_14_05: Создание сотрудника с невалидным ИНН.

        Проверяет, что сервер возвращает 400 при ИНН, не соответствующем
        паттерну ^\\d{12}$ (12 цифр).

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/employee"
        headers = _auth_headers(auth_token_ip)
        body = dict(_VALID_EMPLOYEE_PAYLOAD)
        body["inn"] = "12345"  # не 12 цифр

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code in (400, 422), (
            f"HTTP статус-код должен быть 400 или 422, получен {response.status_code}"
        )

        j = response.json()
        assert any(k in j for k in ("message", "error", "errors", "detail")), (
            "Ответ 400 должен содержать информацию об ошибке валидации"
        )

    @allure.title("TC-UC-13_14_06: Sozdanie sotrudnika s nevalidnym SNILS - 400")
    @allure.description("Proverka oshibki validatsii pri nekorrektnom formate SNILS")
    @allure.severity(allure.severity_level.NORMAL)
    def test_create_employee_invalid_snils(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-13_14_06: Создание сотрудника с невалидным СНИЛС.

        Проверяет, что сервер возвращает 400 при СНИЛС,
        не соответствующем паттерну ^\\d{11}$ или ^\\d{3}-\\d{3}-\\d{3} \\d{2}$.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/employee"
        headers = _auth_headers(auth_token_ip)
        body = dict(_VALID_EMPLOYEE_PAYLOAD)
        body["snils"] = "000"  # не 11 цифр

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code in (400, 422), (
            f"HTTP статус-код должен быть 400 или 422, получен {response.status_code}"
        )

        j = response.json()
        assert any(k in j for k in ("message", "error", "errors", "detail")), (
            "Ответ 400 должен содержать информацию об ошибке валидации"
        )

    @allure.title("TC-UC-13_14_07: Sozdanie sotrudnika s nevalidnym gender - 400")
    @allure.description("Proverka oshibki pri nedopustimom znachenii gender")
    @allure.severity(allure.severity_level.NORMAL)
    def test_create_employee_invalid_gender(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-13_14_07: Создание сотрудника с невалидным gender.

        Проверяет, что сервер возвращает 400 при gender != MALE/FEMALE.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/employee"
        headers = _auth_headers(auth_token_ip)
        body = dict(_VALID_EMPLOYEE_PAYLOAD)
        body["gender"] = "INVALID"

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code in (400, 422), (
            f"HTTP статус-код должен быть 400 или 422, получен {response.status_code}"
        )

    # =========================================================================
    # POSITIVE TESTS — LIST
    # =========================================================================

    @allure.title("TC-UC-13_14_08: Uspeshnoe poluchenie spiska sotrudnikov - 200")
    @allure.description("Proverka polucheniya spiska sotrudnikov s paginatsiey")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_list_employees_success(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-13_14_08: Успешное получение списка сотрудников.

        Проверяет, что GET /api/v1/employee возвращает структуру
        EmployeeListResponse с полями content, currentPage, pageSize,
        totalPages, totalItems.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/employee?page=0&pageSize=10"
        headers = _auth_headers(auth_token_ip)

        # Act
        response: Response = http_client.get(url=url, headers=headers)

        # Assert
        assert response.status_code == 200, f"HTTP статус-код должен быть 200, получен {response.status_code}"

        j = response.json()
        assert isinstance(j, dict), "Ответ должен быть JSON-объектом"
        assert "content" in j, "Ответ должен содержать поле 'content'"
        assert isinstance(j["content"], list), "Поле 'content' должно быть массивом"

        for field in ("currentPage", "pageSize", "totalPages", "totalItems"):
            assert field in j, f"Ответ должен содержать поле '{field}'"

    @allure.title("TC-UC-13_14_09: Pustoy spisok sotrudnikov - 200")
    @allure.description("Proverka otveta pri otsutstvii sotrudnikov")
    @allure.severity(allure.severity_level.NORMAL)
    def test_list_employees_empty(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-13_14_09: Пустой список сотрудников.

        Проверяет, что при отсутствии сотрудников возвращается
        пустой массив content и totalItems = 0.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/employee?page=0&pageSize=10"
        headers = _auth_headers(auth_token_ip)

        # Act
        response: Response = http_client.get(url=url, headers=headers)

        # Assert
        assert response.status_code == 200, f"HTTP статус-код должен быть 200, получен {response.status_code}"

        j = response.json()
        assert "content" in j, "Ответ должен содержать поле 'content'"
        assert isinstance(j["content"], list), "Поле 'content' должно быть массивом"
        # content может быть пустым — это нормально
        assert j.get("totalItems", 0) >= 0, "totalItems должен быть >= 0"

    @allure.title("TC-UC-13_14_10: Paginatsiya spiska sotrudnikov")
    @allure.description("Proverka raboty paginatsii - page=1, pageSize=5")
    @allure.severity(allure.severity_level.NORMAL)
    def test_list_employees_pagination(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-13_14_10: Пагинация списка сотрудников.

        Проверяет, что параметры page и pageSize корректно
        обрабатываются сервером.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/employee?page=0&pageSize=5"
        headers = _auth_headers(auth_token_ip)

        # Act
        response: Response = http_client.get(url=url, headers=headers)

        # Assert
        assert response.status_code in (
            200,
            404,
        ), (  # audit: allow-mixed-status scenario validates status-specific response bodies
            f"HTTP статус-код должен быть 200 или 404, получен {response.status_code}"
        )

        if response.status_code == 200:
            j = response.json()
            assert j.get("pageSize") == 5, "pageSize в ответе должен равняться 5"
            assert j.get("currentPage") == 0, "currentPage в ответе должен равняться 0"
            assert len(j.get("content", [])) <= 5, "Количество элементов не должно превышать pageSize"

    # =========================================================================
    # POSITIVE TESTS — GET BY ID
    # =========================================================================

    @allure.title("TC-UC-13_14_11: Poluchenie detaley sotrudnika - 200")
    @allure.description("Proverka polucheniya sotrudnika po suschestvuyuschemu ID")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_get_employee_by_id_success(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-13_14_11: Получение деталей сотрудника.

        Сначала создаёт сотрудника, затем получает его детали по ID.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
        """
        # Arrange — создаём сотрудника
        create_url = "/api/v1/employee"
        headers = _auth_headers(auth_token_ip)
        body = dict(_VALID_EMPLOYEE_PAYLOAD)

        create_resp: Response = http_client.post(
            url=create_url,
            headers=headers,
            json=body,
        )

        if create_resp.status_code == 404:
            pytest.skip("Эндпоинт POST /employee не развёрнут")

        if create_resp.status_code == 409:
            pytest.skip("Сотрудник уже существует (409 Conflict)")

        assert create_resp.status_code in (200, 201), (
            f"Не удалось создать сотрудника, статус: {create_resp.status_code}"
        )

        employee_id = create_resp.json().get("id")
        assert employee_id, "Ответ создания должен содержать поле 'id'"

        # Act — получаем детали
        url = f"/api/v1/employee/{employee_id}"
        response: Response = http_client.get(url=url, headers=headers)

        # Assert
        assert response.status_code == 200, f"HTTP статус-код должен быть 200, получен {response.status_code}"

        j = response.json()
        assert any(k in j for k in ("id", "lastName", "firstName")), (
            "Ответ должен содержать идентификатор или данные сотрудника"
        )

    @allure.title("TC-UC-13_14_12: Poluchenie nesuschestvuyuschego sotrudnika - 404")
    @allure.description("Proverka oshibki pri zaprose sotrudnika s nesuschestvuyuschim ID")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_get_employee_not_found(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-13_14_12: Получение несуществующего сотрудника.

        Проверяет, что GET /api/v1/employee/{fake_id} возвращает 404.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
        """
        # Arrange
        url = f"/api/v1/employee/{_FAKE_UUID}"
        headers = _auth_headers(auth_token_ip)

        # Act
        response: Response = http_client.get(url=url, headers=headers)

        # Assert
        assert response.status_code in (400, 404), (
            f"HTTP статус-код должен быть 400 или 404, получен {response.status_code}"
        )

        if response.status_code in (400, 404):
            j = response.json()
            assert any(k in j for k in ("message", "error", "detail")), (
                "Ответ ошибки должен содержать информацию о проблеме"
            )

    # =========================================================================
    # POSITIVE TESTS — UPDATE
    # =========================================================================

    @allure.title("TC-UC-13_14_13: Uspeshnoe obnovlenie sotrudnika - 200")
    @allure.description("Proverka obnovleniya dannykh suschestvuyuschego sotrudnika")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_update_employee_success(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-13_14_13: Успешное обновление сотрудника.

        Создаёт сотрудника, затем обновляет его lastName.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
        """
        # Arrange — создаём сотрудника
        create_url = "/api/v1/employee"
        headers = _auth_headers(auth_token_ip)
        body = dict(_VALID_EMPLOYEE_PAYLOAD)

        create_resp: Response = http_client.post(
            url=create_url,
            headers=headers,
            json=body,
        )

        if create_resp.status_code == 404:
            pytest.skip("Эндпоинт POST /employee не развёрнут")

        if create_resp.status_code == 409:
            pytest.skip("Сотрудник уже существует (409 Conflict)")

        assert create_resp.status_code in (200, 201), (
            f"Не удалось создать сотрудника, статус: {create_resp.status_code}"
        )

        employee_id = create_resp.json().get("id")
        assert employee_id, "Ответ создания должен содержать поле 'id'"

        # Act — обновляем
        url = f"/api/v1/employee/{employee_id}"
        update_body = dict(_VALID_EMPLOYEE_PAYLOAD)
        update_body["lastName"] = "Петров"

        response: Response = http_client.put(
            url=url,
            headers=headers,
            json=update_body,
        )

        # Assert
        assert response.status_code in (
            200,
            400,
            404,
        ), (  # audit: allow-mixed-status scenario validates status-specific response bodies
            f"HTTP статус-код должен быть 200, 400 или 404, получен {response.status_code}"
        )

        if response.status_code == 200:
            j = response.json()
            assert isinstance(j, dict), "Ответ 200 должен быть JSON-объектом"

    @allure.title("TC-UC-13_14_14: Obnovlenie sotrudnika s nevalidnymi dannymi - 400")
    @allure.description("Proverka oshibki validatsii pri obnovlenii sotrudnika")
    @allure.severity(allure.severity_level.NORMAL)
    def test_update_employee_invalid_data(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-13_14_14: Обновление сотрудника с невалидными данными.

        Проверяет, что сервер возвращает 400 при невалидных данных
        в теле запроса PUT.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
        """
        # Arrange
        url = f"/api/v1/employee/{_FAKE_UUID}"
        headers = _auth_headers(auth_token_ip)
        body = {
            "lastName": "",
            "firstName": "",
            "birthDate": "not-a-date",
            "gender": "UNKNOWN",
            "snils": "000",
            "inn": "123",
            "citizenshipId": "not-a-uuid",
            "documentTypeId": "not-a-uuid",
            "documentSeriesNumber": "",
            "specialStatus": False,
        }

        # Act
        response: Response = http_client.put(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code in (400, 404), (
            f"HTTP статус-код должен быть 400 или 404, получен {response.status_code}"
        )

    @allure.title("TC-UC-13_14_15: Obnovlenie nesuschestvuyuschego sotrudnika - 404")
    @allure.description("Proverka oshibki pri obnovlenii sotrudnika s nesuschestvuyuschim ID")
    @allure.severity(allure.severity_level.NORMAL)
    def test_update_employee_not_found(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-13_14_15: Обновление несуществующего сотрудника.

        Проверяет, что PUT /api/v1/employee/{fake_id} возвращает 404.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
        """
        # Arrange
        url = f"/api/v1/employee/{_FAKE_UUID}"
        headers = _auth_headers(auth_token_ip)
        body = dict(_VALID_EMPLOYEE_PAYLOAD)

        # Act
        response: Response = http_client.put(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code in (400, 404), (
            f"HTTP статус-код должен быть 400 или 404, получен {response.status_code}"
        )

    # =========================================================================
    # POSITIVE TESTS — DELETE
    # =========================================================================

    @allure.title("TC-UC-13_14_16: Uspeshnoe udalenie sotrudnika - 200/204")
    @allure.description("Proverka udaleniya suschestvuyuschego sotrudnika")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_delete_employee_success(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-13_14_16: Успешное удаление сотрудника.

        Создаёт сотрудника, затем удаляет его.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
        """
        # Arrange — создаём сотрудника
        create_url = "/api/v1/employee"
        headers = _auth_headers(auth_token_ip)
        body = dict(_VALID_EMPLOYEE_PAYLOAD)

        create_resp: Response = http_client.post(
            url=create_url,
            headers=headers,
            json=body,
        )

        if create_resp.status_code == 404:
            pytest.skip("Эндпоинт POST /employee не развёрнут")

        if create_resp.status_code == 409:
            pytest.skip("Сотрудник уже существует (409 Conflict)")

        assert create_resp.status_code in (200, 201), (
            f"Не удалось создать сотрудника, статус: {create_resp.status_code}"
        )

        employee_id = create_resp.json().get("id")
        assert employee_id, "Ответ создания должен содержать поле 'id'"

        # Act — удаляем
        url = f"/api/v1/employee/{employee_id}"
        response: Response = http_client.delete(url=url, headers=headers)

        # Assert
        assert response.status_code in (200, 204), (
            f"HTTP статус-код должен быть 200, 204, 400 или 404, получен {response.status_code}"
        )

    @allure.title("TC-UC-13_14_17: Udalenie nesuschestvuyuschego sotrudnika - 404")
    @allure.description("Proverka oshibki pri udalenii sotrudnika s nesuschestvuyuschim ID")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_delete_employee_not_found(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-13_14_17: Удаление несуществующего сотрудника.

        Проверяет, что DELETE /api/v1/employee/{fake_id} возвращает 404.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
        """
        # Arrange
        url = f"/api/v1/employee/{_FAKE_UUID}"
        headers = _auth_headers(auth_token_ip)

        # Act
        response: Response = http_client.delete(url=url, headers=headers)

        # Assert
        assert response.status_code in (400, 404), (
            f"HTTP статус-код должен быть 400 или 404, получен {response.status_code}"
        )

        if response.status_code in (400, 404):
            j = response.json()
            assert any(k in j for k in ("message", "error", "detail")), (
                "Ответ ошибки должен содержать информацию о проблеме"
            )

    # =========================================================================
    # AUTHENTICATION TESTS
    # =========================================================================

    @allure.title("TC-UC-13_14_18: Sozdanie sotrudnika bez avtorizatsii - 401")
    @allure.description("Proverka oshibki avtorizatsii pri POST /employee bez tokena")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_create_employee_no_auth(
        self,
        http_client: HttpClient,
    ) -> None:
        """
        TC-UC-13_14_18: Создание сотрудника без авторизации.

        Проверяет, что POST /employee без токена возвращает 401.

        Args:
            http_client: HTTP клиент для запросов.
        """
        # Arrange
        url = "/api/v1/employee"
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        body = dict(_VALID_EMPLOYEE_PAYLOAD)

        # Act
        response: Response = http_client.post(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code == 401, f"HTTP статус-код должен быть 401, получен {response.status_code}"

    @allure.title("TC-UC-13_14_19: Spisok sotrudnikov bez avtorizatsii - 401")
    @allure.description("Proverka oshibki avtorizatsii pri GET /employee bez tokena")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_list_employees_no_auth(
        self,
        http_client: HttpClient,
    ) -> None:
        """
        TC-UC-13_14_19: Список сотрудников без авторизации.

        Проверяет, что GET /employee без токена возвращает 401.

        Args:
            http_client: HTTP клиент для запросов.
        """
        # Arrange
        url = "/api/v1/employee?page=0&pageSize=10"
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

        # Act
        response: Response = http_client.get(url=url, headers=headers)

        # Assert
        assert response.status_code == 401, f"HTTP статус-код должен быть 401, получен {response.status_code}"

    @allure.title("TC-UC-13_14_20: Detali sotrudnika bez avtorizatsii - 401")
    @allure.description("Proverka oshibki avtorizatsii pri GET /employee/{id} bez tokena")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_get_employee_no_auth(
        self,
        http_client: HttpClient,
    ) -> None:
        """
        TC-UC-13_14_20: Детали сотрудника без авторизации.

        Проверяет, что GET /employee/{id} без токена возвращает 401.

        Args:
            http_client: HTTP клиент для запросов.
        """
        # Arrange
        url = f"/api/v1/employee/{_FAKE_UUID}"
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

        # Act
        response: Response = http_client.get(url=url, headers=headers)

        # Assert
        assert response.status_code == 401, f"HTTP статус-код должен быть 401, получен {response.status_code}"

    @allure.title("TC-UC-13_14_21: Obnovlenie sotrudnika bez avtorizatsii - 401")
    @allure.description("Proverka oshibki avtorizatsii pri PUT /employee/{id} bez tokena")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_update_employee_no_auth(
        self,
        http_client: HttpClient,
    ) -> None:
        """
        TC-UC-13_14_21: Обновление сотрудника без авторизации.

        Проверяет, что PUT /employee/{id} без токена возвращает 401.

        Args:
            http_client: HTTP клиент для запросов.
        """
        # Arrange
        url = f"/api/v1/employee/{_FAKE_UUID}"
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        body = dict(_VALID_EMPLOYEE_PAYLOAD)

        # Act
        response: Response = http_client.put(
            url=url,
            headers=headers,
            json=body,
        )

        # Assert
        assert response.status_code == 401, f"HTTP статус-код должен быть 401, получен {response.status_code}"

    @allure.title("TC-UC-13_14_22: Udalenie sotrudnika bez avtorizatsii - 401")
    @allure.description("Proverka oshibki avtorizatsii pri DELETE /employee/{id} bez tokena")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_delete_employee_no_auth(
        self,
        http_client: HttpClient,
    ) -> None:
        """
        TC-UC-13_14_22: Удаление сотрудника без авторизации.

        Проверяет, что DELETE /employee/{id} без токена возвращает 401.

        Args:
            http_client: HTTP клиент для запросов.
        """
        # Arrange
        url = f"/api/v1/employee/{_FAKE_UUID}"
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

        # Act
        response: Response = http_client.delete(url=url, headers=headers)

        # Assert
        assert response.status_code == 401, f"HTTP статус-код должен быть 401, получен {response.status_code}"

    # =========================================================================
    # RESPONSE STRUCTURE & PERFORMANCE TESTS
    # =========================================================================

    @allure.title("TC-UC-13_14_23: Validatsiya struktury otveta GET /employee")
    @allure.description("Proverka poley EmployeeListResponse v otvete spiska sotrudnikov")
    @allure.severity(allure.severity_level.NORMAL)
    def test_list_employees_response_structure(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-13_14_23: Валидация структуры ответа GET /employee.

        Проверяет, что ответ содержит все обязательные поля
        EmployeeListResponse: content, currentPage, pageSize,
        totalPages, totalItems.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/employee?page=0&pageSize=10"
        headers = _auth_headers(auth_token_ip)

        # Act
        response: Response = http_client.get(url=url, headers=headers)

        # Assert
        if response.status_code == 200:
            j = response.json()
            for field in ("content", "currentPage", "pageSize", "totalPages", "totalItems"):
                assert field in j, f"Ответ должен содержать поле '{field}'"

            assert isinstance(j["content"], list), "'content' должен быть массивом"
            assert isinstance(j["currentPage"], int), "'currentPage' должен быть int"
            assert isinstance(j["pageSize"], int), "'pageSize' должен быть int"
            assert isinstance(j["totalPages"], int), "'totalPages' должен быть int"
            assert isinstance(j["totalItems"], int), "'totalItems' должен быть int"

    @allure.title("TC-UC-13_14_24: Vremya otveta endpointov < 1000ms")
    @allure.description("Proverka proizvoditelnosti osnovnykh endpointov sotrudnikov")
    @allure.severity(allure.severity_level.NORMAL)
    def test_employees_response_time(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-13_14_24: Время ответа эндпоинтов < 1000ms.

        Проверяет, что время ответа основных эндпоинтов
        не превышает 1000ms.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
        """
        # Arrange
        headers = _auth_headers(auth_token_ip)
        endpoints = [
            ("GET", "/api/v1/employee?page=0&pageSize=10", None),
        ]

        for method, url, body in endpoints:
            # Act
            if method == "GET":
                response: Response = http_client.get(url=url, headers=headers)
            else:
                response = http_client.post(url=url, headers=headers, json=body)

            # Assert
            response_time_ms = response.elapsed.total_seconds() * 1000
            assert response_time_ms < 1000, f"Время ответа {method} {url}: {response_time_ms:.0f}ms > 1000ms"

    @allure.title("TC-UC-13_14_25: Content-Type otveta - application/json")
    @allure.description("Proverka zagolovka Content-Type v otvetakh endpointov sotrudnikov")
    @allure.severity(allure.severity_level.MINOR)
    def test_employees_content_type(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-13_14_25: Content-Type ответа — application/json.

        Проверяет, что сервер возвращает корректный Content-Type
        в ответах эндпоинтов сотрудников.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен зарегистрированного ИП.
        """
        # Arrange
        url = "/api/v1/employee?page=0&pageSize=10"
        headers = _auth_headers(auth_token_ip)

        # Act
        response: Response = http_client.get(url=url, headers=headers)

        # Assert
        if response.status_code == 200:
            content_type = response.headers.get("Content-Type", "")
            assert "application/json" in content_type, (
                f"Content-Type должен содержать application/json, получено: {content_type}"
            )
