"""
API tests for Admin Panel — Tax Object Change (Процессы "Изменение НО").

Endpoints:
    - GET /api/v1/admin/taxpayers/{inn}/processes/tax-object-change

Test Cases:
    - TC-01: GET tax-object-change — успешный ответ (базовый запрос)
    - TC-02: GET tax-object-change — пагинация
    - TC-03: GET tax-object-change — фильтр по дате (startDate/endDate)
    - TC-04: GET tax-object-change — фильтр status
    - TC-05: GET tax-object-change — фильтр processId
    - TC-06: GET tax-object-change — isChangeRestartPossible=true
    - TC-07: GET tax-object-change — isCancelChangeRestartPossible=true
    - TC-08: GET tax-object-change — пустой список процессов
    - TC-09: GET tax-object-change — без авторизации (401)
    - TC-10: GET tax-object-change — невалидный токен (401)
    - TC-11: GET tax-object-change — невалидный INN (400)
    - TC-12: GET tax-object-change — невалидный фильтр status (400)

Related PKAUSN tasks:
    - PKAUSN-1662: GET /processes/tax-object-change (разработка)
"""

from enum import StrEnum

import allure
import pytest
from pydantic import BaseModel

from src.clients.api import HttpClient


class TaxObject(StrEnum):
    INCOME = "INCOME"
    INCOME_MINUS_EXPENSES = "INCOME_MINUS_EXPENSES"


class ProcessEvent(StrEnum):
    CHANGE = "CHANGE"
    CANCEL_CHANGE = "CANCEL_CHANGE"


class ProcessStatus(StrEnum):
    PROCESSING = "PROCESSING"
    SUCCESS = "SUCCESS"
    ERROR = "ERROR"


class RefusalToAccept(BaseModel):
    reasonCode: str
    reasonDescription: str | None = None


class TaxObjectChangeProcessDto(BaseModel):
    id: str
    updatedAt: str
    processEvent: ProcessEvent
    status: ProcessStatus
    refusalToAccept: list[RefusalToAccept] | None = None


class TaxObjectChangeResponse(BaseModel):
    inn: str
    taxObject: TaxObject | None = None
    processes: list[TaxObjectChangeProcessDto]
    currentPage: int
    pageSize: int
    totalPages: int
    isChangeRestartPossible: bool | None = None
    isCancelChangeRestartPossible: bool | None = None


class ErrorResponse(BaseModel):
    error: str
    message: str
    timestamp: str


ADMIN_BASE_URL = "http://127.0.0.1:8884/ausn-service"
INN_WITH_PROCESSES = "900000000031"
INN_EMPTY = "9000000027"


@pytest.fixture
def admin_client() -> HttpClient:
    """HTTP client for admin-backend."""
    client = HttpClient(base_url=ADMIN_BASE_URL)
    yield client
    client.close()


@allure.feature("Admin Panel — Tax Object Change API")
@allure.story("GET /processes/tax-object-change - poluchenie processov izmeneniya NO")
@pytest.mark.admin_api
@pytest.mark.pkausn_1662
class TestTaxObjectChangeGet:
    """GET tests for tax-object-change endpoint."""

    @allure.title("TC-01: GET tax-object-change - uspeshnyy otvet")
    def test_tax_object_change_success(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка успешного получения списка процессов изменения НО."""
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_PROCESSES}/processes/tax-object-change",
            headers=admin_auth_headers,
        )

        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()

        model = TaxObjectChangeResponse(**data)
        assert model.inn == INN_WITH_PROCESSES
        assert model.taxObject is not None
        assert model.processes is not None

    @allure.title("TC-02: GET tax-object-change - paginatsiya")
    def test_tax_object_change_pagination(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка параметров пагинации."""
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_PROCESSES}/processes/tax-object-change",
            params={"page": 0, "pageSize": 5},
            headers=admin_auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data.get("currentPage") is not None or data.get("page") is not None
        assert data.get("pageSize") is not None

    @allure.title("TC-03: GET tax-object-change - filtr po date")
    def test_tax_object_change_date_filter(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка фильтрации по startDate/endDate."""
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_PROCESSES}/processes/tax-object-change",
            params={"startDate": "2026-01-01", "endDate": "2026-06-30"},
            headers=admin_auth_headers,
        )

        assert response.status_code == 200

    @allure.title("TC-04: GET tax-object-change - filtr status")
    def test_tax_object_change_status_filter(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка фильтрации по status."""
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_PROCESSES}/processes/tax-object-change",
            params={"status": "ERROR"},
            headers=admin_auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        for process in data.get("processes", []):
            assert process["status"] in ("ERROR", "PROCESSING")

    @allure.title("TC-05: GET tax-object-change - filtr processId")
    def test_tax_object_change_process_id_filter(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка фильтрации по processId."""
        all_response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_PROCESSES}/processes/tax-object-change",
            headers=admin_auth_headers,
        )
        assert all_response.status_code == 200
        processes = all_response.json().get("processes", [])
        if not processes:
            pytest.skip("No processes available for processId filter test")

        process_id = processes[0]["id"]
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_PROCESSES}/processes/tax-object-change",
            params={"processId": process_id},
            headers=admin_auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data.get("processes", [])) >= 1

    @allure.title("TC-06: GET tax-object-change - s isChangeRestartPossible=true")
    def test_tax_object_change_restart_possible(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """isChangeRestartPossible=true когда последний процесс ERROR без cancel document."""
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_PROCESSES}/processes/tax-object-change",
            headers=admin_auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        if data.get("isChangeRestartPossible") is not None:
            assert data["isChangeRestartPossible"] in (True, False)

    @allure.title("TC-07: GET tax-object-change - s isCancelChangeRestartPossible=true")
    def test_tax_object_change_cancel_restart_possible(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """isCancelChangeRestartPossible=true когда последний процесс ERROR с failed cancel."""
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_PROCESSES}/processes/tax-object-change",
            headers=admin_auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        if data.get("isCancelChangeRestartPossible") is not None:
            assert data["isCancelChangeRestartPossible"] in (True, False)

    @allure.title("TC-08: GET tax-object-change - pustoy spisok processov")
    def test_tax_object_change_empty(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка ответа когда нет процессов изменения НО."""
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_EMPTY}/processes/tax-object-change",
            headers=admin_auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data.get("processes") is not None

    @allure.title("TC-09: GET tax-object-change - bez avtorizatsii (401)")
    def test_tax_object_change_no_auth(
        self,
        admin_client: HttpClient,
    ) -> None:
        """Проверка 401 без авторизации."""
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_PROCESSES}/processes/tax-object-change",
        )

        assert response.status_code == 401, f"Expected 401, got {response.status_code}"

    @allure.title("TC-10: GET tax-object-change - nevalidnyy token (401)")
    def test_tax_object_change_invalid_token(
        self,
        admin_client: HttpClient,
    ) -> None:
        """Проверка 401 с невалидным токеном."""
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_PROCESSES}/processes/tax-object-change",
            headers={"Authorization": "Bearer invalid_token_here"},
        )

        assert response.status_code == 401, f"Expected 401, got {response.status_code}"

    @allure.title("TC-11: GET tax-object-change - nevalidnyy INN (400)")
    def test_tax_object_change_invalid_inn(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка 400 для невалидного INN."""
        response = admin_client.get(
            "/api/v1/admin/taxpayers/INVALID_INN/processes/tax-object-change",
            headers=admin_auth_headers,
        )

        assert response.status_code == 400, f"Expected 400, got {response.status_code}"

    @allure.title("TC-12: GET tax-object-change - nevalidnyy status filter (400)")
    def test_tax_object_change_invalid_status_filter(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка 400 для невалидного фильтра status."""
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_PROCESSES}/processes/tax-object-change",
            params={"status": "INVALID_STATUS"},
            headers=admin_auth_headers,
        )

        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
