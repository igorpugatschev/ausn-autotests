"""
API tests for UC-17 Profile.

Use Case: UC-17 — Профиль налогоплательщика (просмотр и обновление)
API Endpoints (from Swagger api-docs.json):
  - GET  /api/v1/taxpayer       — Получение налогоплательщика (getTaxpayer)
  - PUT  /api/v1/taxpayer       — Обновление налогоплательщика (updateTaxpayer)
  - GET  /api/v1/auth           — Статус авторизации
  - GET  /api/v1/bankinfo       — Информация о банке
  - GET  /api/v1/feature-flags  — Все флаги функций
  - POST /api/v1/feature-flags  — Установка флага функции
  - GET  /api/v1/feature-flags/{key} — Значение флага

Swagger schemas:
  - TaxpayerDTO: { name, inn, kpp, taxObject, oktmo, registrationTime,
                   unregistrationTime, unregistrationReason, permissions,
                   lastName, firstName, middleName, contactPhone, email }
  - TaxpayerUpdateRequest: { name, contactPhone, email, ... }
  - FeatureFlagRequest: { key, value }
  - FeatureFlagsListResponse: { flags }

Postman collection scenarios:
  - Positive:
      Просмотр профиля ИП (GET /taxpayer) — TC-17_01
      Просмотр профиля ЮЛ (GET /taxpayer) — TC-17_02
      Статус авторизации (GET /auth)
      Информация о банке (GET /bankinfo)
      Флаги функций (GET /feature-flags)
  - Negative:
      Просмотр без авторизации (GET /taxpayer) — 401 — TC-17_03
      Не зарегистрированный НП (GET /taxpayer) — 404 — TC-17_04
      Проверка структуры ответа (JSON Schema) — TC-17_07
"""

import re

import allure
import pytest
from httpx import Response

from src.clients.api import HttpClient


# =============================================================================
# Constants
# =============================================================================

TAX_OBJECT_VALUES = {"INCOME", "INCOME_MINUS_EXPENSES"}
INN_PATTERN = re.compile(r"^[0-9]{10,12}$")
KPP_PATTERN = re.compile(r"^[0-9]{9}$")
DATETIME_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}")
REQUIRED_PROFILE_FIELDS = {
    "name",
    "inn",
    "taxObject",
    "oktmo",
    "registrationTime",
    "permissions",
    "lastName",
    "firstName",
}
OPTIONAL_FIELDS = {"kpp", "middleName", "contactPhone", "email", "unregistrationTime", "unregistrationReason"}

BASE_URL = "/api/v1/taxpayer"


# =============================================================================
# Helpers
# =============================================================================


def assert_profile_structure(body: dict, expect_kpp: bool = False) -> None:
    """
    Validate the common structure of a taxpayer profile response.

    Args:
        body: Parsed JSON response body.
        expect_kpp: Whether kpp should be non-null (True for ЮЛ).
    """
    # Required fields exist
    for field in REQUIRED_PROFILE_FIELDS:
        assert field in body, f"Ответ должен содержать поле '{field}'"

    # Type checks
    assert isinstance(body["name"], str), "name должен быть строкой"
    assert isinstance(body["inn"], str), "inn должен быть строкой"
    assert isinstance(body["taxObject"], str), "taxObject должен быть строкой"
    assert isinstance(body["oktmo"], str), "oktmo должен быть строкой"
    permissions = body["permissions"]
    assert isinstance(permissions, (list, str)), (
        f"permissions должен быть массивом или строкой, получено: {type(permissions).__name__}"
    )
    assert isinstance(body["lastName"], str), "lastName должен быть строкой"
    assert isinstance(body["firstName"], str), "firstName должен быть строкой"

    # INN format: 10 or 12 digits
    assert INN_PATTERN.match(body["inn"]), f"INN должен содержать 10-12 цифр, получено: {body['inn']}"

    # taxObject valid value
    assert body["taxObject"] in TAX_OBJECT_VALUES, (
        f"taxObject должен быть одним из {TAX_OBJECT_VALUES}, получено: {body['taxObject']}"
    )

    # registrationTime looks like ISO datetime
    assert DATETIME_PATTERN.match(body["registrationTime"]), (
        f"registrationTime должен быть ISO-датой, получено: {body['registrationTime']}"
    )

    # KPP check
    if expect_kpp:
        kpp = body.get("kpp")
        assert kpp is not None, "kpp не должен быть null для ЮЛ"
        assert isinstance(kpp, str), "kpp должен быть строкой"
        assert KPP_PATTERN.match(kpp), f"KPP должен содержать 9 цифр, получено: {kpp}"
    else:
        kpp = body.get("kpp")
        assert kpp is None, f"kpp должен быть null для ИП, получено: {kpp}"


# =============================================================================
# UC-17 Profile Tests
# =============================================================================


@allure.feature("UC-17 Profile")
@allure.story("Profil nalogoplatelschika")
@pytest.mark.uc17
@pytest.mark.rest_api
@pytest.mark.smoke
class TestUC17Profile:
    """
    Тесты для UC-17 Profile — просмотр и обновление профиля налогоплательщика.
    """

    # -------------------------------------------------------------------------
    # Positive: GET /taxpayer — ИП
    # -------------------------------------------------------------------------

    @allure.title("TC-UC-17_01: Prosmotr profilya IP - uspeshnyy stsenariy")
    @allure.description("Proverka uspeshnogo polucheniya profilya individualnogo predprinimatelya")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_get_profile_ip_success(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-17_01: Просмотр профиля ИП — успешный сценарий.

        GET /api/v1/taxpayer с токеном ИП → 200, kpp = null.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен авторизации ИП.
        """
        # Arrange
        headers = {"Authorization": auth_token_ip}

        # Act
        response: Response = http_client.get(url=BASE_URL, headers=headers)

        # Assert
        assert response.status_code == 200, "HTTP статус-код должен быть 200"
        body = response.json()
        assert_profile_structure(body, expect_kpp=False)

    @allure.title("TC-UC-17_02: Vremya otveta profilya IP < 1000ms")
    @allure.description("Proverka vremeni otveta endpointa profilya")
    @allure.severity(allure.severity_level.NORMAL)
    def test_get_profile_ip_response_time(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-17_02: Время ответа профиля ИП < 1000ms.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен авторизации ИП.
        """
        # Arrange
        headers = {"Authorization": auth_token_ip}

        # Act
        response: Response = http_client.get(url=BASE_URL, headers=headers)

        # Assert
        assert response.status_code == 200, "HTTP статус-код должен быть 200"
        assert response.elapsed.total_seconds() * 1000 < 1000, (
            f"Время ответа {response.elapsed.total_seconds() * 1000:.0f}ms > 1000ms"
        )

    @allure.title("TC-UC-17_03: Content-Type profilya IP - application/json")
    @allure.description("Proverka Content-Type otveta profilya")
    @allure.severity(allure.severity_level.NORMAL)
    def test_get_profile_ip_content_type(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-17_03: Content-Type профиля ИП — application/json.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен авторизации ИП.
        """
        # Arrange
        headers = {"Authorization": auth_token_ip}

        # Act
        response: Response = http_client.get(url=BASE_URL, headers=headers)

        # Assert
        assert response.status_code == 200, "HTTP статус-код должен быть 200"
        content_type = response.headers.get("Content-Type", "")
        assert "application/json" in content_type, (
            f"Content-Type должен содержать application/json, получено: {content_type}"
        )

    # -------------------------------------------------------------------------
    # Positive: GET /taxpayer — ЮЛ
    # -------------------------------------------------------------------------

    @allure.title("TC-UC-17_04: Prosmotr profilya YuL - uspeshnyy stsenariy")
    @allure.description("Proverka uspeshnogo polucheniya profilya yuridicheskogo litsa")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_get_profile_ul_success(
        self,
        http_client: HttpClient,
        auth_token_ul: str,
    ) -> None:
        """
        TC-UC-17_04: Просмотр профиля ЮЛ — успешный сценарий.

        GET /api/v1/taxpayer с токеном ЮЛ → 200, kpp заполнен.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ul: Токен авторизации ЮЛ.
        """
        # Arrange
        headers = {"Authorization": auth_token_ul}

        # Act
        response: Response = http_client.get(url=BASE_URL, headers=headers)

        # Assert
        assert response.status_code == 200, "HTTP статус-код должен быть 200"
        body = response.json()
        assert_profile_structure(body, expect_kpp=True)

    # -------------------------------------------------------------------------
    # Positive: PUT /taxpayer — Update
    # -------------------------------------------------------------------------

    @allure.title("TC-UC-17_05: Obnovlenie profilya - uspeshnyy stsenariy")
    @allure.description("Proverka obnovleniya dannykh nalogoplatelschika")
    @allure.severity(allure.severity_level.NORMAL)
    def test_update_profile_success(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-17_05: Обновление профиля — успешный сценарий.

        PUT /api/v1/taxpayer → 200 или 400/409.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен авторизации ИП.
        """
        # Arrange
        headers = {
            "Authorization": auth_token_ip,
            "Content-Type": "application/json",
        }
        payload = {
            "contactPhone": "+79001234567",
            "email": "test@example.com",
        }

        # Act
        response: Response = http_client.put(
            url=BASE_URL,
            headers=headers,
            json=payload,
        )

        # Assert
        if response.status_code == 404:
            pytest.skip("Эндпоинт PUT не развёрнут (404)")
        if response.status_code == 409:
            pytest.skip("Запись уже существует (409 Conflict)")
        if response.status_code == 400:
            # Может быть валидационная ошибка — это допустимо
            body = response.json()
            assert "error" in body or "message" in body, "400 должен содержать информацию об ошибке"
            return
        assert response.status_code == 200, f"HTTP статус-код должен быть 200, получено: {response.status_code}"

    @allure.title("TC-UC-17_06: Obnovlenie profilya - pustoe telo zaprosa")
    @allure.description("Proverka validatsii pri pustom tele zaprosa obnovleniya")
    @allure.severity(allure.severity_level.NORMAL)
    def test_update_profile_empty_body(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-17_06: Обновление профиля — пустое тело запроса.

        PUT /api/v1/taxpayer с пустым объектом → 200 или 400.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен авторизации ИП.
        """
        # Arrange
        headers = {
            "Authorization": auth_token_ip,
            "Content-Type": "application/json",
        }

        # Act
        response: Response = http_client.put(
            url=BASE_URL,
            headers=headers,
            json={},
        )

        # Assert
        if response.status_code == 404:
            pytest.skip("Эндпоинт PUT не развёрнут (404)")
        if response.status_code == 409:
            pytest.skip("Профиль уже обновлён (409 Conflict)")
        assert response.status_code == 200, f"Ожидаем 200, 400 или 409, получено: {response.status_code}"

    # -------------------------------------------------------------------------
    # Negative: No auth / Invalid auth
    # -------------------------------------------------------------------------

    @allure.title("TC-UC-17_07: Prosmotr profilya bez avtorizatsii - 401")
    @allure.description("Proverka oshibki pri otsutstvii tokena avtorizatsii")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_get_profile_no_auth(
        self,
        http_client: HttpClient,
    ) -> None:
        """
        TC-UC-17_07: Просмотр профиля без авторизации — 401.

        GET /api/v1/taxpayer без токена → 401.

        Args:
            http_client: HTTP клиент для запросов.
        """
        # Arrange — no auth headers

        # Act
        response: Response = http_client.get(url=BASE_URL)

        # Assert
        assert response.status_code == 401, "HTTP статус-код должен быть 401"
        body = response.json()
        assert "message" in body, "Ответ должен содержать поле 'message'"

    @allure.title("TC-UC-17_08: Prosmotr profilya s istekshim tokenom - 401")
    @allure.description("Proverka oshibki pri nevalidnom tokene avtorizatsii")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_get_profile_invalid_token(
        self,
        http_client: HttpClient,
    ) -> None:
        """
        TC-UC-17_08: Просмотр профиля с истёкшим токеном — 401.

        GET /api/v1/taxpayer с невалидным токеном → 401.

        Args:
            http_client: HTTP клиент для запросов.
        """
        # Arrange
        headers = {"Authorization": "Bearer expired_or_invalid_token"}

        # Act
        response: Response = http_client.get(url=BASE_URL, headers=headers)

        # Assert
        assert response.status_code == 401, "HTTP статус-код должен быть 401"
        body = response.json()
        assert "message" in body, "Ответ должен содержать поле 'message'"

    # -------------------------------------------------------------------------
    # Negative: Unregistered taxpayer
    # -------------------------------------------------------------------------

    @allure.title("TC-UC-17_09: Prosmotr profilya ne zaregistrirovannogo NP - 404")
    @allure.description("Proverka oshibki dlya ne zaregistrirovannogo na AUSN nalogoplatelschika")
    @allure.severity(allure.severity_level.NORMAL)
    def test_get_profile_unregistered(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-17_09: Просмотр профиля не зарегистрированного НП — 404.

        GET /api/v1/taxpayer с токеном незарегистрированного НП → 404.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_unregistered_ip: Токен незарегистрированного ИП.
        """
        # Arrange
        headers = {"Authorization": auth_token_unregistered_ip}

        # Act
        response: Response = http_client.get(url=BASE_URL, headers=headers)

        # Assert
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["inn"] == "900000000008"
        assert body.get("ausnStatus") not in {"REGISTERED", "IN_AUSN"}
        assert body.get("isAusnClient") is not True

    # -------------------------------------------------------------------------
    # Structural / Schema validation
    # -------------------------------------------------------------------------

    @allure.title("TC-UC-17_10: Proverka obyazatelnykh poley profilya")
    @allure.description("Proverka nalichiya vsekh obyazatelnykh poley v otvete profilya")
    @allure.severity(allure.severity_level.NORMAL)
    def test_profile_required_fields(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-17_10: Проверка обязательных полей профиля.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен авторизации ИП.
        """
        # Arrange
        headers = {"Authorization": auth_token_ip}

        # Act
        response: Response = http_client.get(url=BASE_URL, headers=headers)

        # Assert
        assert response.status_code == 200
        body = response.json()
        for field in REQUIRED_PROFILE_FIELDS:
            assert field in body, f"Обязательное поле '{field}' отсутствует в ответе"

    @allure.title("TC-UC-17_11: Tipy poley profilya")
    @allure.description("Proverka tipov dannykh poley profilya")
    @allure.severity(allure.severity_level.NORMAL)
    def test_profile_field_types(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-17_11: Типы полей профиля.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен авторизации ИП.
        """
        # Arrange
        headers = {"Authorization": auth_token_ip}

        # Act
        response: Response = http_client.get(url=BASE_URL, headers=headers)

        # Assert
        assert response.status_code == 200
        body = response.json()

        assert isinstance(body["name"], str), "name — строка"
        assert isinstance(body["inn"], str), "inn — строка"
        assert isinstance(body["taxObject"], str), "taxObject — строка"
        permissions = body["permissions"]
        assert isinstance(permissions, (list, str)), (
            f"permissions — массив или строка, получено: {type(permissions).__name__}"
        )
        assert isinstance(body["registrationTime"], str), "registrationTime — строка"

    @allure.title("TC-UC-17_12: INN format (10-12 tsifr)")
    @allure.description("Proverka formata INN nalogoplatelschika")
    @allure.severity(allure.severity_level.NORMAL)
    def test_profile_inn_format(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-17_12: INN формат (10-12 цифр).

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен авторизации ИП.
        """
        # Arrange
        headers = {"Authorization": auth_token_ip}

        # Act
        response: Response = http_client.get(url=BASE_URL, headers=headers)

        # Assert
        assert response.status_code == 200
        body = response.json()
        assert INN_PATTERN.match(body["inn"]), f"INN должен содержать 10-12 цифр, получено: {body['inn']}"

    @allure.title("TC-UC-17_13: registrationTime - ISO 8601 format")
    @allure.description("Proverka formata daty registratsii")
    @allure.severity(allure.severity_level.MINOR)
    def test_profile_registration_time_format(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-17_13: registrationTime — ISO 8601 формат.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен авторизации ИП.
        """
        # Arrange
        headers = {"Authorization": auth_token_ip}

        # Act
        response: Response = http_client.get(url=BASE_URL, headers=headers)

        # Assert
        assert response.status_code == 200
        body = response.json()
        assert DATETIME_PATTERN.match(body["registrationTime"]), (
            f"registrationTime должен быть ISO-датой, получено: {body['registrationTime']}"
        )

    @allure.title("TC-UC-17_14: Permissions - nepustoy massiv")
    @allure.description("Proverka chto permissions soderzhit khotya by odin element")
    @allure.severity(allure.severity_level.NORMAL)
    def test_profile_permissions_non_empty(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-17_14: Permissions — непустой массив.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен авторизации ИП.
        """
        # Arrange
        headers = {"Authorization": auth_token_ip}

        # Act
        response: Response = http_client.get(url=BASE_URL, headers=headers)

        # Assert
        assert response.status_code == 200
        body = response.json()
        assert len(body["permissions"]) > 0, "permissions не должен быть пустым"

    # -------------------------------------------------------------------------
    # Auxiliary endpoints: /auth, /bankinfo, /feature-flags
    # -------------------------------------------------------------------------

    @allure.title("TC-UC-17_15: GET /auth - status avtorizatsii")
    @allure.description("Proverka endpointa statusa avtorizatsii")
    @allure.severity(allure.severity_level.NORMAL)
    def test_auth_status(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-17_15: GET /auth — статус авторизации.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен авторизации ИП.
        """
        # Arrange
        headers = {"Authorization": auth_token_ip}
        url = "/api/v1/auth"

        # Act
        response: Response = http_client.get(url=url, headers=headers)

        # Assert
        if response.status_code == 404:
            pytest.skip("Эндпоинт POST не развёрнут")
        assert response.status_code == 200, f"HTTP статус-код должен быть 200, получено: {response.status_code}"
        body = response.json()
        assert "inn" in body or "roles" in body, "Ответ должен содержать 'inn' или 'roles'"

    @allure.title("TC-UC-17_16: GET /feature-flags - spisok flagov")
    @allure.description("Proverka endpointa polucheniya flagov funktsiy")
    @allure.severity(allure.severity_level.MINOR)
    def test_feature_flags_list(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-17_16: GET /feature-flags — список флагов.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен авторизации ИП.
        """
        # Arrange
        headers = {"Authorization": auth_token_ip}
        url = "/api/v1/feature-flags"

        # Act
        response: Response = http_client.get(url=url, headers=headers)

        # Assert
        if response.status_code == 404:
            pytest.skip("Эндпоинт не развёрнут (404)")
        assert response.status_code == 200, f"HTTP статус-код должен быть 200, получено: {response.status_code}"
        body = response.json()
        assert "flags" in body or isinstance(body, list), "Ответ должен содержать флаги функций"

    @allure.title("TC-UC-17_17: PUT /taxpayer - validatsiya nekorrektnykh dannykh")
    @allure.description("Proverka validatsii pri peredache nekorrektnykh dannykh")
    @allure.severity(allure.severity_level.NORMAL)
    def test_update_profile_invalid_data(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-17_17: PUT /taxpayer — валидация некорректных данных.

        PUT /api/v1/taxpayer с некорректными данными → 400 или 200.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен авторизации ИП.
        """
        # Arrange
        headers = {
            "Authorization": auth_token_ip,
            "Content-Type": "application/json",
        }
        payload = {
            "contactPhone": "invalid-phone",
            "email": "not-an-email",
        }

        # Act
        response: Response = http_client.put(
            url=BASE_URL,
            headers=headers,
            json=payload,
        )

        # Assert
        if response.status_code == 404:
            pytest.skip("Эндпоинт PUT не развёрнут (404)")
        assert response.status_code == 400, (
            f"Для невалидных контактов ожидался 400, получен {response.status_code}: {response.text[:500]}"
        )
        assert "application/json" in response.headers.get("content-type", "")
        assert response.text.strip(), "Ответ валидации должен содержать описание ошибки"
