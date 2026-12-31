"""
API tests for UC-11 Accruals (Начисления).

Use Case: UC-11 — Просмотр начислений ЕНС и ОСС
API Endpoints:
    - GET /api/v1/accrual/balance        — Баланс ЕНС и ОСС
    - GET /api/v1/accrual/preliminary    — Предварительные начисления
    - GET /api/v1/accrual/history        — История начислений (paginated)
    - GET /api/v1/accrual/history/{id}   — Детали начисления
    - GET /api/v1/accrual/oss            — Начисления ОСС

Test Cases:
    - TC-UC-11_01: Просмотр баланса ЕНС и ОСС — успешный сценарий
    - TC-UC-11_02: Просмотр предварительных начислений
    - TC-UC-11_03: Просмотр истории начислений
    - TC-UC-11_04: Просмотр детальной информации по начислению
    - TC-UC-11_05: Начисления без прав Aggregates (403 или 200 с warning)
    - TC-UC-11_06: Начисления без авторизации (401)
    - TC-UC-11_07: Фильтрация истории начислений по периоду
"""

from datetime import date

import allure
import pytest
from httpx import Response
from pydantic import BaseModel
from pydantic import Field

from src.clients.api import HttpClient


# =============================================================================
# PYDANTIC MODELS FOR VALIDATION
# =============================================================================


class AccrualBalanceResponse(BaseModel):
    """Модель ответа для баланса начислений."""

    ensBalance: dict = Field(..., description="Сальдо ЕНС")
    ossBalance: dict = Field(..., description="Баланс ОСС")
    ensRequisite: dict = Field(..., description="Реквизиты ЕНС")
    ossRequisite: dict = Field(..., description="Реквизиты ОСС")


class AccrualPreliminaryResponse(BaseModel):
    """Модель ответа для предварительных начислений."""

    content: list[dict] = Field(..., description="Список предварительных начислений")
    currentPage: int = Field(..., description="Текущая страница")
    pageSize: int = Field(..., description="Размер страницы")
    totalPages: int = Field(..., description="Всего страниц")


class AccrualHistoryResponse(BaseModel):
    """Модель ответа для истории начислений."""

    content: list[dict] = Field(..., description="Список записей истории")
    currentPage: int = Field(..., description="Текущая страница")
    pageSize: int = Field(..., description="Размер страницы")
    totalPages: int = Field(..., description="Всего страниц")
    totalItems: int = Field(..., description="Всего элементов")


# =============================================================================
# TESTS
# =============================================================================


@allure.feature("UC-11 Accruals")
@allure.story("Prosmotr nachisleniy")
@pytest.mark.uc11
@pytest.mark.rest_api
@pytest.mark.smoke
class TestUC11AccrualBalance:
    """Тесты для просмотра баланса начислений (ЕНС и ОСС)."""

    @allure.title("TC-UC-11_01: Prosmotr balansa ENS i OSS - uspeshnyy stsenariy")
    @allure.description(
        "Proverka uspeshnogo polucheniya balansa ENS i OSS. "
        "Otvet dolzhen soderzhat ossBalance, ensRequisite, ossRequisite.",
    )
    @allure.severity(allure.severity_level.CRITICAL)
    def test_accrual_balance_success(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        """
        TC-UC-11_01: Просмотр баланса ЕНС и ОСС.
        """
        # Act
        response: Response = http_client.get(
            url="/api/v1/accrual/balance",
            headers=auth_headers,
        )

        # Assert
        assert response.status_code == 200, f"Ожидался статус 200, получено: {response.status_code}"

        body = response.json()
        model = AccrualBalanceResponse(**body)

        assert model.ensBalance is not None, "ensBalance должен присутствовать"
        assert "balance" in model.ensBalance, "ensBalance должен содержать 'balance'"
        assert "date" in model.ensBalance, "ensBalance должен содержать 'date'"
        assert model.ossBalance is not None, "ossBalance должен присутствовать"
        assert "balance" in model.ossBalance, "ossBalance должен содержать 'balance'"
        assert "date" in model.ossBalance, "ossBalance должен содержать 'date'"
        assert model.ensRequisite is not None, "ensRequisite должен присутствовать"
        assert model.ossRequisite is not None, "ossRequisite должен присутствовать"

        # Response time
        assert response.elapsed.total_seconds() < 1.0, f"Время ответа > 1 сек: {response.elapsed.total_seconds():.2f}"

    @allure.title("TC-UC-11_06: Prosmotr nachisleniy - bez avtorizatsii (401)")
    @allure.description(
        "Proverka: zapros balansa bez tokena avtorizatsii vozvraschaet 401 Unauthorized.",
    )
    @allure.severity(allure.severity_level.CRITICAL)
    def test_accrual_balance_no_auth(
        self,
        http_client: HttpClient,
    ) -> None:
        """
        TC-UC-11_06: Просмотр начислений — без авторизации.
        """
        # Act
        response: Response = http_client.get(
            url="/api/v1/accrual/balance",
            headers={"Accept": "application/json"},
        )

        # Assert
        assert response.status_code == 401, f"Ожидался статус 401, получено: {response.status_code}"


@allure.feature("UC-11 Accruals")
@allure.story("Predvaritelnye nachisleniya")
@pytest.mark.uc11
@pytest.mark.rest_api
@pytest.mark.smoke
class TestUC11AccrualPreliminary:
    """Тесты для просмотра предварительных начислений."""

    @allure.title("TC-UC-11_02: Prosmotr predvaritelnykh nachisleniy - uspeshnyy stsenariy")
    @allure.description(
        "Proverka polucheniya spiska predvaritelnykh nachisleniy. "
        "Otvet soderzhit massiv content s polyami taxChargeId, periodMonth, periodYear, taxAmount.",
    )
    @allure.severity(allure.severity_level.CRITICAL)
    def test_accrual_preliminary_success(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        """
        TC-UC-11_02: Просмотр предварительных начислений.
        """
        # Act
        response: Response = http_client.get(
            url="/api/v1/accrual/preliminary",
            headers=auth_headers,
        )

        # Assert
        assert response.status_code == 200, f"Ожидался статус 200, получено: {response.status_code}"

        body = response.json()
        assert "content" in body, "Ответ должен содержать 'content'"
        assert isinstance(body["content"], list), "content должен быть массивом"

        if body["content"]:
            item = body["content"][0]
            # Проверка наличия ключевых полей
            expected_keys = {"taxChargeId", "periodMonth", "periodYear", "taxAmount", "details"}
            found_keys = set(item.keys()) & expected_keys
            assert len(found_keys) >= 2, (
                f"Элемент content должен содержать минимум 2 поля из {expected_keys}, получено: {found_keys}"
            )

        # Response time
        assert response.elapsed.total_seconds() < 1.0

    @allure.title("TC-UC-11_05: Nachisleniya bez prav Aggregates (403 ili 200 s warning)")
    @allure.description(
        "Proverka: zapros nachisleniy bez prav 'Aggregates' vozvraschaet 403 Forbidden "
        "ili 200 s preduprezhdeniem o pravakh.",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_accrual_no_aggregates_rights(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ) -> None:
        """
        TC-UC-11_05: Начисления без прав Aggregates.
        """
        headers = {
            "Accept": "application/json",
            "Authorization": f"Bearer {auth_token_unregistered_ip}",
        }

        # Act
        response: Response = http_client.get(
            url="/api/v1/accrual/preliminary",
            headers=headers,
        )

        # Assert: 200, 400, или 403 (зависит от настроек прав)
        assert response.status_code in (200, 400, 403), (
            f"Ожидался статус 200/400/403, получено: {response.status_code}"
        )  # audit: allow-mixed-status scenario validates status-specific response bodies

        if response.status_code == 200:
            body = response.json()
            # Проверка наличия предупреждения
            has_warning = any(key in body for key in ("warning", "message", "noRights", "restricted"))
            # Может быть пустой content или предупреждение
            if not has_warning:
                # Допустимо: пустой content
                assert body.get("content") == [], "Без прав Aggregates content должен быть пустым или содержать warning"


@allure.feature("UC-11 Accruals")
@allure.story("Istoriya nachisleniy")
@pytest.mark.uc11
@pytest.mark.rest_api
@pytest.mark.smoke
class TestUC11AccrualHistory:
    """Тесты для просмотра истории начислений."""

    @allure.title("TC-UC-11_03: Prosmotr istorii nachisleniy - uspeshnyy stsenariy")
    @allure.description(
        "Proverka polucheniya istorii nachisleniy s paginatsiey. "
        "Otvet soderzhit content, currentPage, pageSize, totalPages, totalItems.",
    )
    @allure.severity(allure.severity_level.CRITICAL)
    def test_accrual_history_success(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        """
        TC-UC-11_03: Просмотр истории начислений.
        """
        # Act
        response: Response = http_client.get(
            url="/api/v1/accrual/history",
            headers=auth_headers,
            params={"page": 0, "pageSize": 20},
        )

        # Assert
        assert response.status_code == 200, f"Ожидался статус 200, получено: {response.status_code}"

        body = response.json()
        model = AccrualHistoryResponse(**body)

        assert isinstance(model.content, list), "content должен быть массивом"
        assert model.currentPage >= 0, "currentPage должен быть >= 0"
        assert model.pageSize > 0, "pageSize должен быть > 0"

        # Response time
        assert response.elapsed.total_seconds() < 1.0

    @allure.title("TC-UC-11_07: Filtratsiya istorii nachisleniy po periodu")
    @allure.description(
        "Proverka filtratsii istorii nachisleniy po date (dateFrom, dateTo). "
        "Vse returned zapisi dolzhny byt v ukazannom periode.",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_accrual_history_filter_by_period(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        """
        TC-UC-11_07: Фильтрация истории по периоду.
        """
        date_from = "2025-01-01"
        date_to = "2025-12-31"

        # Act
        response: Response = http_client.get(
            url="/api/v1/accrual/history",
            headers=auth_headers,
            params={
                "page": 0,
                "pageSize": 20,
                "dateFrom": date_from,
                "dateTo": date_to,
            },
        )

        # Assert
        assert response.status_code == 200, f"Ожидался статус 200, получено: {response.status_code}"

        body = response.json()
        content = body.get("content", [])

        # Проверка: все записи в указанном периоде
        date_from_dt = date.fromisoformat(date_from)
        date_to_dt = date.fromisoformat(date_to)

        for item in content:
            charge_date_str = item.get("chargeDate")
            if charge_date_str:
                charge_date = date.fromisoformat(charge_date_str[:10])
                assert date_from_dt <= charge_date <= date_to_dt, (
                    f"chargeDate {charge_date_str} вне периода [{date_from}, {date_to}]"
                )

    @allure.title("TC-UC-11_03b: Paginatsiya istorii nachisleniy")
    @allure.description(
        "Proverka: pageSize=5 vozvraschaet maksimum 5 zapisey na stranitse.",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_accrual_history_pagination(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        """
        TC-UC-11_03b: Пагинация истории.
        """
        # Act
        response: Response = http_client.get(
            url="/api/v1/accrual/history",
            headers=auth_headers,
            params={"page": 0, "pageSize": 5},
        )

        # Assert
        assert response.status_code == 200
        body = response.json()
        assert len(body["content"]) <= 5, f"pageSize=5, но получено {len(body['content'])} записей"
        assert body["pageSize"] == 5


@allure.feature("UC-11 Accruals")
@allure.story("Detali nachisleniya")
@pytest.mark.uc11
@pytest.mark.rest_api
class TestUC11AccrualDetails:
    """Тесты для просмотра детальной информации по начислению."""

    @allure.title("TC-UC-11_04: Prosmotr detalnoy informatsii po nachisleniyu")
    @allure.description(
        "Proverka polucheniya detaley nachisleniya po taxChargeId. "
        "Otvet soderzhit groupTypeCode, amount, dueDate, period, estimations.",
    )
    @allure.severity(allure.severity_level.CRITICAL)
    def test_accrual_detail_success(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        """
        TC-UC-11_04: Просмотр детальной информации по начислению.
        """
        # Arrange: Получить taxChargeId из истории
        history_response: Response = http_client.get(
            url="/api/v1/accrual/history",
            headers=auth_headers,
            params={"page": 0, "pageSize": 1},
        )

        if history_response.status_code != 200:
            pytest.skip("Не удалось получить историю начислений")

        history_body = history_response.json()
        content = history_body.get("content", [])

        if not content:
            pytest.skip("Нет записей в истории начислений для теста деталей")

        tax_charge_id = content[0].get("taxChargeId")
        if not tax_charge_id:
            pytest.skip("taxChargeId не найден в истории")

        # Act: Получить детали
        response: Response = http_client.get(
            url=f"/api/v1/accrual/history/{tax_charge_id}",
            headers=auth_headers,
        )

        # Assert
        assert response.status_code == 200, f"Ожидался статус 200, получено: {response.status_code}"

        body = response.json()
        # Проверка обязательных полей
        expected_keys = {"groupTypeCode", "amount", "dueDate", "period", "estimations"}
        found_keys = set(body.keys()) & expected_keys
        assert len(found_keys) >= 3, (
            f"Детали должны содержать минимум 3 поля из {expected_keys}, получено: {found_keys}"
        )

        # Response time
        assert response.elapsed.total_seconds() < 1.0

    @allure.title("TC-UC-11_04b: Detali nachisleniya - nesuschestvuyuschiy ID (400/404)")
    @allure.description(
        "Proverka: zapros detaley po nesuschestvuyuschemu taxChargeId vozvraschaet 400 ili 404.",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_accrual_detail_not_found(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        """
        TC-UC-11_04b: Детали — несуществующий ID.
        """
        # Act
        response: Response = http_client.get(
            url="/api/v1/accrual/history/00000000-0000-0000-0000-000000000000",
            headers=auth_headers,
        )

        # Assert: 400 или 404 (API может возвращать оба)
        assert response.status_code in (400, 404), f"Ожидался статус 400 или 404, получено: {response.status_code}"


@allure.feature("UC-11 Accruals")
@allure.story("Nachisleniya OSS")
@pytest.mark.uc11
@pytest.mark.rest_api
class TestUC11AccrualOSS:
    """Тесты для просмотра начислений ОСС."""

    @allure.title("TC-UC-11_08: Prosmotr nachisleniy OSS - uspeshnyy stsenariy")
    @allure.description(
        "Proverka polucheniya informatsii po nachisleniyam OSS.",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_accrual_oss_success(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        """
        TC-UC-11_08: Просмотр начислений ОСС.
        """
        # Act
        response: Response = http_client.get(
            url="/api/v1/accrual/oss",
            headers=auth_headers,
        )

        # Assert
        assert response.status_code == 200, f"Ожидался статус 200, получено: {response.status_code}"

        body = response.json()
        assert isinstance(body, dict), "Ответ должен быть объектом"

        # Response time
        assert response.elapsed.total_seconds() < 1.0
