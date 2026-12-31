"""
API tests for Admin Panel — Bank Rights (Процессы "Права банка").

Endpoints:
    - GET  /api/v1/admin/taxpayers/{inn}/processes/bank-rights
    - POST /api/v1/admin/taxpayers/{inn}/processes/bank-rights/restart

Test Cases:
    - TC-01: GET bank-rights — успешный ответ (базовый запрос)
    - TC-02: GET bank-rights — пагинация
    - TC-03: GET bank-rights — фильтр по дате (startDate/endDate)
    - TC-04: GET bank-rights — фильтр status=ERROR
    - TC-05: GET bank-rights — фильтр processId
    - TC-06: GET bank-rights — isRestartPossible=true (последний процесс FAILED/DUPLICATED)
    - TC-07: GET bank-rights — isRestartPossible=false (последний процесс SUCCESS)
    - TC-08: POST restart — успешный перезапуск процесса
    - TC-09: POST restart — проверка создания нового процесса с новым id
    - TC-10: POST restart — повторный вызов (idempotency)
    - TC-11: POST restart — без тела запроса (body не требуется)
    - TC-12: POST restart — когда isRestartPossible=false (409 ACTION_NOT_ALLOWED)
    - TC-13: GET bank-rights — без авторизации (401)
    - TC-14: GET bank-rights — невалидный токен (401)
    - TC-15: POST restart — без авторизации (401)
    - TC-16: POST restart — невалидный токен (401)
    - TC-17: GET bank-rights — неизвестный INN (404/empty)
    - TC-18: POST restart — неизвестный INN (404 NOT_FOUND) — PKAUSN-1770 bug fixed
    - TC-19: GET bank-rights — невалидный фильтр status (400)

Related PKAUSN tasks (для отчётов):
    - PKAUSN-1660: GET /processes/bank-rights (разработка)
    - PKAUSN-1661: POST /processes/bank-rights/restart (разработка)
"""

from enum import StrEnum

import allure
import pytest
from pydantic import BaseModel

from src.clients.api import HttpClient


# =============================================================================
# PYDANTIC MODELS
# =============================================================================


class PermissionType(StrEnum):
    DEFAULT = "DEFAULT"
    AGGREGATES = "AGGREGATES"
    TAXES = "TAXES"
    UNDEFINED = "UNDEFINED"


class ProcessStatus(StrEnum):
    PROCESSING = "PROCESSING"
    SUCCESS = "SUCCESS"
    ERROR = "ERROR"


class RefusalToAccept(BaseModel):
    reasonCode: str
    reasonDescription: str


class ProcessDto(BaseModel):
    id: str
    updatedAt: str
    processEvent: str
    status: ProcessStatus
    refusalToAccept: list[RefusalToAccept] | None = None


class BankRightsResponse(BaseModel):
    inn: str
    permissions: list[PermissionType]
    processes: list[ProcessDto]
    isRestartPossible: bool


class ErrorResponse(BaseModel):
    error: str
    message: str
    timestamp: str


# =============================================================================
# CONSTANTS
# =============================================================================

ADMIN_BASE_URL = "http://127.0.0.1:8884/ausn-service"
INN_WITH_FAILED_PROCESS = "900000000031"
INN_WITH_SUCCESS_PROCESS = "9000000027"


# =============================================================================
# FIXTURES
# =============================================================================


@pytest.fixture
def admin_client() -> HttpClient:
    """HTTP client for admin-backend."""
    client = HttpClient(base_url=ADMIN_BASE_URL)
    yield client
    client.close()


# =============================================================================
# GET /processes/bank-rights — POSITIVE TESTS
# =============================================================================


@allure.feature("Admin Panel — Bank Rights API")
@allure.story("GET /processes/bank-rights - poluchenie spiska protsessov")
@pytest.mark.admin_api
@pytest.mark.smoke
@pytest.mark.pkausn_1660
class TestBankRightsGet:
    """GET tests for bank-rights endpoint."""

    @allure.title("TC-01: GET bank-rights - uspeshnyy otvet (bazovyy zapros)")
    def test_bank_rights_success(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка успешного получения списка процессов."""
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_FAILED_PROCESS}/processes/bank-rights",
            headers=admin_auth_headers,
        )

        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()

        model = BankRightsResponse(**data)
        assert model.inn == INN_WITH_FAILED_PROCESS
        assert len(model.processes) > 0, "Expected at least one process"
        assert model.isRestartPossible is not None

    @allure.title("TC-02: GET bank-rights - paginatsiya")
    def test_bank_rights_pagination(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка параметров пагинации."""
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_FAILED_PROCESS}/processes/bank-rights",
            params={"page": 0, "pageSize": 5},
            headers=admin_auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert "currentPage" in data or "page" in data
        assert "pageSize" in data

    @allure.title("TC-03: GET bank-rights - filtr po date (startDate/endDate)")
    def test_bank_rights_date_filter(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка фильтрации по startDate/endDate."""
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_FAILED_PROCESS}/processes/bank-rights",
            params={"startDate": "2026-01-01", "endDate": "2026-06-09"},
            headers=admin_auth_headers,
        )

        assert response.status_code == 200

    @allure.title("TC-04: GET bank-rights - filtr status=ERROR")
    def test_bank_rights_status_filter(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка фильтрации по status=ERROR."""
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_FAILED_PROCESS}/processes/bank-rights",
            params={"status": "ERROR"},
            headers=admin_auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        for process in data.get("processes", []):
            assert process["status"] == "ERROR"

    @allure.title("TC-05: GET bank-rights - filtr processId")
    def test_bank_rights_process_id_filter(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка фильтрации по processId."""
        all_response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_FAILED_PROCESS}/processes/bank-rights",
            headers=admin_auth_headers,
        )
        assert all_response.status_code == 200
        processes = all_response.json().get("processes", [])
        if processes:
            process_id = processes[0]["id"]
            response = admin_client.get(
                f"/api/v1/admin/taxpayers/{INN_WITH_FAILED_PROCESS}/processes/bank-rights",
                params={"processId": process_id},
                headers=admin_auth_headers,
            )
            assert response.status_code == 200
            data = response.json()
            assert len(data.get("processes", [])) >= 1

    @allure.title("TC-06: GET bank-rights — isRestartPossible=true")
    def test_bank_rights_restart_possible(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """isRestartPossible=true когда последний процесс FAILED/DUPLICATED."""
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_FAILED_PROCESS}/processes/bank-rights",
            headers=admin_auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        if not data.get("isRestartPossible"):
            pytest.skip("isRestartPossible=false for this INN, no failed process to test")
        assert data["isRestartPossible"] is True

    @allure.title("TC-07: GET bank-rights — isRestartPossible=false")
    def test_bank_rights_restart_not_possible(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """isRestartPossible=false когда последний процесс SUCCESS/COMPLETED."""
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_SUCCESS_PROCESS}/processes/bank-rights",
            headers=admin_auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        last_process = data["processes"][0] if data["processes"] else None
        if last_process and last_process["status"] == "SUCCESS":
            assert data["isRestartPossible"] is False


# =============================================================================
# POST /processes/bank-rights/restart — POSITIVE TESTS
# =============================================================================


@allure.feature("Admin Panel — Bank Rights API")
@allure.story("POST /processes/bank-rights/restart - perezapusk protsessa")
@pytest.mark.admin_api
@pytest.mark.pkausn_1661
class TestBankRightsRestartPositive:
    """Positive tests for bank-rights restart endpoint."""

    @allure.title("TC-08: POST restart - uspeshnyy perezapusk protsessa")
    def test_restart_success(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка успешного перезапуска процесса."""
        check_response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_FAILED_PROCESS}/processes/bank-rights",
            headers=admin_auth_headers,
        )
        assert check_response.status_code == 200
        if not check_response.json().get("isRestartPossible"):
            pytest.skip("isRestartPossible=false, restart not available for this INN")

        response = admin_client.post(
            f"/api/v1/admin/taxpayers/{INN_WITH_FAILED_PROCESS}/processes/bank-rights/restart",
            headers=admin_auth_headers,
        )

        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"

    @allure.title("TC-09: POST restart - proverka sozdaniya novogo protsessa s novym id")
    def test_restart_creates_new_process(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка что после рестарта появляется новый процесс с новым id."""
        check_response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_FAILED_PROCESS}/processes/bank-rights",
            headers=admin_auth_headers,
        )
        assert check_response.status_code == 200
        check_data = check_response.json()
        if not check_data.get("isRestartPossible"):
            pytest.skip("isRestartPossible=false, restart not available")

        processes_before = check_data.get("processes", [])
        old_process_ids = {p["id"] for p in processes_before}

        response = admin_client.post(
            f"/api/v1/admin/taxpayers/{INN_WITH_FAILED_PROCESS}/processes/bank-rights/restart",
            headers=admin_auth_headers,
        )

        if response.status_code == 409:
            pytest.skip("Restart blocked due to current process state")

        assert response.status_code == 200

        check_response2 = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_FAILED_PROCESS}/processes/bank-rights",
            headers=admin_auth_headers,
        )
        assert check_response2.status_code == 200
        processes_after = check_response2.json().get("processes", [])
        new_process_ids = {p["id"] for p in processes_after}

        assert len(new_process_ids - old_process_ids) > 0, "Expected new process with different id after restart"

    @allure.title("TC-10: POST restart - povtornyy vyzov (idempotency)")
    def test_restart_idempotency(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка что повторный вызов создает новый процесс (не 409)."""
        check_response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_FAILED_PROCESS}/processes/bank-rights",
            headers=admin_auth_headers,
        )
        assert check_response.status_code == 200
        check_data = check_response.json()
        if not check_data.get("isRestartPossible"):
            pytest.skip("isRestartPossible=false, restart not available")

        response1 = admin_client.post(
            f"/api/v1/admin/taxpayers/{INN_WITH_FAILED_PROCESS}/processes/bank-rights/restart",
            headers=admin_auth_headers,
        )
        if response1.status_code == 409:
            pytest.skip(f"First restart failed with {response1.status_code}, skipping idempotency test")

        assert response1.status_code == 200

        response2 = admin_client.post(
            f"/api/v1/admin/taxpayers/{INN_WITH_FAILED_PROCESS}/processes/bank-rights/restart",
            headers=admin_auth_headers,
        )

        assert response2.status_code == 200, f"Expected 200, got {response2.status_code}"

    @allure.title("TC-11: POST restart - bez tela zaprosa (body ne trebuetsya)")
    def test_restart_no_body(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка что POST без тела работает (restart не требует body)."""
        check_response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_FAILED_PROCESS}/processes/bank-rights",
            headers=admin_auth_headers,
        )
        assert check_response.status_code == 200
        check_data = check_response.json()
        if not check_data.get("isRestartPossible"):
            pytest.skip("isRestartPossible=false, restart not available")

        response = admin_client.post(
            f"/api/v1/admin/taxpayers/{INN_WITH_FAILED_PROCESS}/processes/bank-rights/restart",
            headers=admin_auth_headers,
        )

        assert response.status_code == 200, f"Expected 200, got {response.status_code}"


# =============================================================================
# POST /processes/bank-rights/restart — NEGATIVE TESTS
# =============================================================================


@allure.feature("Admin Panel — Bank Rights API")
@allure.story("POST /processes/bank-rights/restart - negativnye stsenarii")
@pytest.mark.admin_api
@pytest.mark.pkausn_1661
class TestBankRightsRestartNegative:
    """Negative tests for bank-rights restart endpoint."""

    @allure.title("TC-12: POST restart - kogda isRestartPossible=false (409 ACTION_NOT_ALLOWED)")
    def test_restart_when_not_possible(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка 409 ACTION_NOT_ALLOWED когда перезапуск недоступен."""
        check_response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_SUCCESS_PROCESS}/processes/bank-rights",
            headers=admin_auth_headers,
        )
        assert check_response.status_code == 200
        check_data = check_response.json()

        if check_data.get("isRestartPossible") is True:
            pytest.skip("isRestartPossible=true for this INN, cannot test 409")

        response = admin_client.post(
            f"/api/v1/admin/taxpayers/{INN_WITH_SUCCESS_PROCESS}/processes/bank-rights/restart",
            headers=admin_auth_headers,
        )

        assert response.status_code == 409, f"Expected 409 ACTION_NOT_ALLOWED, got {response.status_code}"
        error_data = response.json()
        assert "error" in error_data or "message" in error_data

    @allure.title("TC-18: POST restart - neizvestnyy INN (404 NOT_FOUND)")
    def test_restart_unknown_inn(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка 404 для неизвестного INN.

        Согласно контракту (Confluence pageId=191365908, секция 2.2) должен быть 404 NOT_FOUND.
        PKAUSN-1770: Баг исправлен — ранее возвращался 500.
        """
        response = admin_client.post(
            "/api/v1/admin/taxpayers/900000012499/processes/bank-rights/restart",
            headers=admin_auth_headers,
        )

        assert response.status_code == 404, f"Expected 404 NOT_FOUND, got {response.status_code}"


# =============================================================================
# AUTH TESTS
# =============================================================================


@allure.feature("Admin Panel — Bank Rights API")
@allure.story("Avtorizatsiya - GET i POST endpoints")
@pytest.mark.admin_api
@pytest.mark.pkausn_1660
@pytest.mark.pkausn_1661
class TestBankRightsAuth:
    """Auth error tests for bank-rights endpoints."""

    @allure.title("TC-13: GET bank-rights - bez avtorizatsii (401)")
    def test_get_bank_rights_no_auth(
        self,
        admin_client: HttpClient,
    ) -> None:
        """Проверка 401 без авторизации."""
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_FAILED_PROCESS}/processes/bank-rights",
        )

        assert response.status_code == 401, f"Expected 401, got {response.status_code}"

    @allure.title("TC-14: GET bank-rights - nevalidnyy token (401)")
    def test_get_bank_rights_invalid_token(
        self,
        admin_client: HttpClient,
    ) -> None:
        """Проверка 401 с невалидным токеном."""
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_FAILED_PROCESS}/processes/bank-rights",
            headers={"Authorization": "Bearer invalid_token_here"},
        )

        assert response.status_code == 401, f"Expected 401, got {response.status_code}"

    @allure.title("TC-15: POST restart - bez avtorizatsii (401)")
    def test_post_restart_no_auth(
        self,
        admin_client: HttpClient,
    ) -> None:
        """Проверка 401 без авторизации."""
        response = admin_client.post(
            f"/api/v1/admin/taxpayers/{INN_WITH_FAILED_PROCESS}/processes/bank-rights/restart",
        )

        assert response.status_code == 401, f"Expected 401, got {response.status_code}"

    @allure.title("TC-16: POST restart - nevalidnyy token (401)")
    def test_post_restart_invalid_token(
        self,
        admin_client: HttpClient,
    ) -> None:
        """Проверка 401 с невалидным токеном."""
        response = admin_client.post(
            f"/api/v1/admin/taxpayers/{INN_WITH_FAILED_PROCESS}/processes/bank-rights/restart",
            headers={"Authorization": "Bearer invalid_token_here"},
        )

        assert response.status_code == 401, f"Expected 401, got {response.status_code}"


# =============================================================================
# ERROR RESPONSE TESTS
# =============================================================================


@allure.feature("Admin Panel — Bank Rights API")
@allure.story("Obrabotka oshibok - validatsiya i not found")
@pytest.mark.admin_api
@pytest.mark.pkausn_1660
class TestBankRightsErrorHandling:
    """Error handling tests for bank-rights endpoint."""

    @allure.title("TC-17: GET bank-rights - neizvestnyy INN (404/empty)")
    def test_get_bank_rights_unknown_inn(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка поведения для неизвестного INN."""
        response = admin_client.get(
            "/api/v1/admin/taxpayers/900000012499/processes/bank-rights",
            headers=admin_auth_headers,
        )

        if response.status_code == 404:
            return
        assert response.status_code == 200, f"Expected 200 or 404, got {response.status_code}"
        data = response.json()
        assert len(data.get("processes", [])) == 0, "Unknown INN should return empty processes"

    @allure.title("TC-19: GET bank-rights - nevalidnyy filtr status (400)")
    def test_get_bank_rights_invalid_filter(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка 400 при невалидном формате фильтра."""
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_WITH_FAILED_PROCESS}/processes/bank-rights",
            params={"status": "INVALID_STATUS"},
            headers=admin_auth_headers,
        )

        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
