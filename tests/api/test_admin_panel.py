"""
API tests for Admin Panel — Taxpayers, Operations, Auth endpoints.

Endpoints:
    - GET  /api/v1/admin/taxpayers
    - GET  /api/v1/admin/taxpayers/{inn}
    - GET  /api/v1/admin/taxpayers/{inn}/operations
    - GET  /api/v1/admin/taxpayers/{inn}/operations/{id}
    - GET  /api/v1/admin/taxpayers/{inn}/operations/{id}/history
    - GET  /api/v1/admin/taxpayers/{inn}/processes/bank-rights
    - GET  /api/v1/admin/auth/config
    - POST /api/v1/admin/auth/login
    - POST /api/v1/admin/auth/logout
    - GET  /api/v1/admin/test

Test Cases: TC-01 to TC-24
"""

from enum import StrEnum

import allure
import pytest
from pydantic import BaseModel

from src.clients.api import HttpClient
from src.config.settings import settings


# =============================================================================
# PYDANTIC MODELS
# =============================================================================


class AusnStatus(StrEnum):
    IS_IN_AUSN = "IS_IN_AUSN"
    WAS_IN_AUSN = "WAS_IN_AUSN"
    WILL_BE_IN_AUSN = "WILL_BE_IN_AUSN"


class OperationStatus(StrEnum):
    INIT = "INIT"
    PROCESSING = "PROCESSING"
    FAILED = "FAILED"
    FINISHED = "FINISHED"


class CashFlowDirection(StrEnum):
    INCOMING = "INCOMING"
    OUTGOING = "OUTGOING"


class TaxpayerShort(BaseModel):
    inn: str
    ausnStatus: AusnStatus


class TaxpayerDetail(BaseModel):
    inn: str
    ausnStatus: str
    bindPartnerStatus: str
    name: str
    taxObject: str
    oktmo: str
    registrationTime: str
    permissions: list[str]
    lastName: str
    firstName: str
    patronymic: str | None = None
    email: str | None = None
    phone: str | None = None


class Operation(BaseModel):
    id: str
    traceId: str
    amount: str
    status: OperationStatus
    categorySource: str
    cashFlowDirection: CashFlowDirection | None = None
    operationDate: str | None = None


class OperationDetail(Operation):
    inn: str
    paymentPurpose: str | None = None
    lastModifiedDate: str | None = None
    markUpItems: list[dict] = []
    payer: dict = {}
    recipient: dict = {}


class HistoryEvent(BaseModel):
    changerSide: str
    eventType: str
    oldValue: str | None = None
    newValue: str | None = None
    changedAt: str | None = None


class OperationHistory(BaseModel):
    inn: str
    id: str
    events: list[HistoryEvent]


# =============================================================================
# CONSTANTS
# =============================================================================

ADMIN_BASE_URL = "http://127.0.0.1:8884/ausn-service"
INN_IP = "900000000031"
INN_UL = "9000000027"
INN_UNREGISTERED = "900000000008"


# =============================================================================
# FIXTURES
# =============================================================================


@pytest.fixture
def admin_client() -> HttpClient:
    client = HttpClient(base_url=ADMIN_BASE_URL)
    yield client
    client.close()


def _admin_login_payload() -> dict[str, str]:
    if not settings.admin_auth_username or not settings.admin_auth_password:
        pytest.skip("Admin auth login is not configured: set admin_auth_username and admin_auth_password")
    if not (settings.admin_auth_provider or settings.admin_auth_url.rstrip("/").endswith("/auth/login")):
        pytest.skip(
            "Admin auth login endpoint is not configured: set admin_auth_provider or admin_auth_url=/auth/login"
        )

    payload = {
        "login": settings.admin_auth_username,
        "password": settings.admin_auth_password,
    }
    if settings.admin_auth_provider:
        payload["provider"] = settings.admin_auth_provider
    return payload


# =============================================================================
# TAXPAYERS LIST TESTS
# =============================================================================


@allure.feature("Admin Panel — Taxpayers")
@allure.story("GET /taxpayers - spisok nalogoplatelschikov")
@pytest.mark.admin_panel
@pytest.mark.admin_api
@pytest.mark.smoke
class TestTaxpayersList:
    @allure.title("TC-01: GET /taxpayers - spisok s paginatsiey")
    def test_taxpayers_list_pagination(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        response = admin_client.get(
            "/api/v1/admin/taxpayers",
            params={"page": 0, "pageSize": 10},
            headers=admin_auth_headers,
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        assert "content" in data
        assert "currentPage" in data
        assert "pageSize" in data
        assert "totalPages" in data
        assert isinstance(data["content"], list)

    @allure.title("TC-02: GET /taxpayers - filtr po ausnStatus")
    def test_taxpayers_list_filter_status(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        response = admin_client.get(
            "/api/v1/admin/taxpayers",
            params={"ausnStatus": "WAS_IN_AUSN"},
            headers=admin_auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "totalPages" in data


# =============================================================================
# TAXPAYER DETAIL TESTS
# =============================================================================


@allure.feature("Admin Panel — Taxpayers")
@allure.story("GET /taxpayers/{inn} - detali nalogoplatelschika")
@pytest.mark.admin_panel
@pytest.mark.admin_api
class TestTaxpayerDetail:
    @allure.title("TC-03: GET /taxpayers/{inn} - uspeshnyy otvet")
    def test_taxpayer_detail_success(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_IP}",
            headers=admin_auth_headers,
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        assert data["inn"] == INN_IP
        assert "ausnStatus" in data
        assert "permissions" in data

    @allure.title("TC-04: GET /taxpayers/{inn} - neizvestnyy INN")
    def test_taxpayer_detail_unknown_inn(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        response = admin_client.get(
            "/api/v1/admin/taxpayers/900000012499",
            headers=admin_auth_headers,
        )
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"

    @allure.title("TC-05: GET /taxpayers/{inn} - validatsiya struktury")
    def test_taxpayer_detail_structure(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_IP}",
            headers=admin_auth_headers,
        )
        assert response.status_code == 200
        model = TaxpayerDetail(**response.json())
        assert model.inn == INN_IP


# =============================================================================
# OPERATIONS LIST TESTS
# =============================================================================


@allure.feature("Admin Panel — Operations")
@allure.story("GET /taxpayers/{inn}/operations - spisok operatsiy")
@pytest.mark.admin_panel
@pytest.mark.admin_api
class TestOperationsList:
    @allure.title("TC-06: GET /operations - spisok s paginatsiey")
    def test_operations_list_pagination(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_IP}/operations",
            params={"page": 0, "pageSize": 5},
            headers=admin_auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "content" in data
        assert "totalPages" in data

    @allure.title("TC-07: GET /operations - filtr po status")
    def test_operations_list_filter_status(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_IP}/operations",
            params={"status": "FAILED"},
            headers=admin_auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        for op in data.get("content", []):
            assert op["status"] == "FAILED"

    @allure.title("TC-08: GET /operations - filtr po date")
    def test_operations_list_filter_date(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_IP}/operations",
            params={"startDate": "2026-01-01", "endDate": "2026-06-09"},
            headers=admin_auth_headers,
        )
        assert response.status_code == 200


# =============================================================================
# OPERATION DETAIL TESTS
# =============================================================================


@allure.feature("Admin Panel — Operations")
@allure.story("GET /taxpayers/{inn}/operations/{id} - detali operatsii")
@pytest.mark.admin_panel
@pytest.mark.admin_api
class TestOperationDetail:
    @allure.title("TC-09: GET /operations/{id} - uspeshnyy otvet")
    def test_operation_detail_success(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        list_resp = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_IP}/operations",
            params={"page": 0, "pageSize": 1},
            headers=admin_auth_headers,
        )
        assert list_resp.status_code == 200
        operations = list_resp.json().get("content", [])
        if not operations:
            pytest.skip("No operations available")

        op_id = operations[0]["id"]
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_IP}/operations/{op_id}",
            headers=admin_auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["inn"] == INN_IP
        assert data["id"] == op_id

    @allure.title("TC-10: GET /operations/{id} - neizvestnyy ID")
    def test_operation_detail_unknown_id(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_IP}/operations/unknown-id-12345",
            headers=admin_auth_headers,
        )
        assert response.status_code == 404


# =============================================================================
# OPERATION HISTORY TESTS
# =============================================================================


@allure.feature("Admin Panel — Operations")
@allure.story("GET /taxpayers/{inn}/operations/{id}/history - istoriya")
@pytest.mark.admin_panel
@pytest.mark.admin_api
class TestOperationHistory:
    @allure.title("TC-11: GET /operations/{id}/history - istoriya s sobytiyami")
    def test_operation_history_with_events(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        list_resp = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_IP}/operations",
            params={"page": 0, "pageSize": 5},
            headers=admin_auth_headers,
        )
        assert list_resp.status_code == 200
        operations = list_resp.json().get("content", [])
        if not operations:
            pytest.skip("No operations available")

        op_id = operations[0]["id"]
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_IP}/operations/{op_id}/history",
            headers=admin_auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["inn"] == INN_IP
        assert data["id"] == op_id
        assert "events" in data

    @allure.title("TC-12: GET /operations/{id}/history - pustaya istoriya")
    def test_operation_history_empty(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_IP}/operations/404fc2b5-6911-4a7d-a7c6-1e17ddf8c8c6/history",
            headers=admin_auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["events"] == []


# =============================================================================
# AUTH CONFIG TESTS
# =============================================================================


@allure.feature("Admin Panel — Auth")
@allure.story("GET /admin/auth/config - konfiguratsiya avtorizatsii")
@pytest.mark.admin_panel
@pytest.mark.admin_api
class TestAuthConfig:
    @allure.title("TC-13: GET /auth/config - vozvraschaet authFormUrl")
    def test_auth_config_returns_form_url(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        response = admin_client.get(
            "/api/v1/admin/auth/config",
            headers=admin_auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "authFormUrl" in data
        assert data["authFormUrl"].startswith("http")


# =============================================================================
# AUTH LOGIN TESTS
# =============================================================================


@allure.feature("Admin Panel — Auth")
@allure.story("POST /admin/auth/login - vkhod v sistemu")
@pytest.mark.admin_panel
@pytest.mark.admin_api
class TestAuthLogin:
    @allure.title("TC-14: POST /auth/login - uspeshnyy vkhod")
    def test_login_success(
        self,
        admin_client: HttpClient,
    ) -> None:
        response = admin_client.post(
            "/api/v1/admin/auth/login",
            json=_admin_login_payload(),
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"

        data = response.json()
        assert data.get("accessToken"), "Expected accessToken in admin auth response"

    @allure.title("TC-15: POST /auth/login - nevernye credentials")
    def test_login_invalid_credentials(
        self,
        admin_client: HttpClient,
    ) -> None:
        response = admin_client.post(
            "/api/v1/admin/auth/login",
            json={"login": "wrong", "password": "wrong"},
        )
        assert response.status_code == 401


# =============================================================================
# AUTH LOGOUT TESTS
# =============================================================================


@allure.feature("Admin Panel — Auth")
@allure.story("POST /admin/auth/logout - vykhod iz sistemy")
@pytest.mark.admin_panel
@pytest.mark.admin_api
class TestAuthLogout:
    @allure.title("TC-16: POST /auth/logout - uspeshnyy vykhod")
    def test_logout_success(
        self,
        admin_client: HttpClient,
    ) -> None:
        login_response = admin_client.post(
            "/api/v1/admin/auth/login",
            json=_admin_login_payload(),
        )
        assert login_response.status_code == 200, (
            f"Expected login 200, got {login_response.status_code}: {login_response.text}"
        )

        refresh_token = login_response.json().get("refreshToken")
        if not refresh_token:
            pytest.skip("Admin auth response does not contain refreshToken")

        response = admin_client.post(
            "/api/v1/admin/auth/logout",
            json={"refreshToken": refresh_token},
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"


# =============================================================================
# TEST ENDPOINT
# =============================================================================


@allure.feature("Admin Panel — System")
@allure.story("GET /admin/test - testovyy endpoint")
@pytest.mark.admin_panel
@pytest.mark.admin_api
class TestAdminTest:
    @allure.title("TC-17: GET /admin/test — health check")
    def test_admin_test_health(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        response = admin_client.get(
            "/api/v1/admin/test",
            headers=admin_auth_headers,
        )
        assert response.status_code == 200


# =============================================================================
# ERROR CASES — AUTH
# =============================================================================


@allure.feature("Admin Panel — Auth Errors")
@allure.story("Error cases - avtorizatsiya")
@pytest.mark.admin_panel
@pytest.mark.admin_api
class TestAuthErrors:
    @allure.title("TC-18: GET /taxpayers - bez avtorizatsii")
    def test_taxpayers_no_auth(
        self,
        admin_client: HttpClient,
    ) -> None:
        response = admin_client.get("/api/v1/admin/taxpayers")
        assert response.status_code == 401

    @allure.title("TC-19: GET /taxpayers - nevalidnyy token")
    def test_taxpayers_invalid_token(
        self,
        admin_client: HttpClient,
    ) -> None:
        response = admin_client.get(
            "/api/v1/admin/taxpayers",
            headers={"Authorization": "Bearer invalid_token"},
        )
        assert response.status_code == 401

    @allure.title("TC-20: GET /operations - bez avtorizatsii")
    def test_operations_no_auth(
        self,
        admin_client: HttpClient,
    ) -> None:
        response = admin_client.get(
            f"/api/v1/admin/taxpayers/{INN_IP}/operations",
        )
        assert response.status_code == 401

    @allure.title("TC-21: POST /auth/login - bez body")
    def test_login_no_body(
        self,
        admin_client: HttpClient,
    ) -> None:
        response = admin_client.post(
            "/api/v1/admin/auth/login",
            content="",
        )
        assert response.status_code in (400, 415)


# =============================================================================
# PAGINATION TESTS
# =============================================================================


@allure.feature("Admin Panel — Pagination")
@allure.story("Pagination dlya vsekh spiskovykh endpointov")
@pytest.mark.admin_panel
@pytest.mark.admin_api
class TestPagination:
    @allure.title("TC-24: GET /taxpayers - proverka pageSize")
    def test_taxpayers_page_size(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        response = admin_client.get(
            "/api/v1/admin/taxpayers",
            params={"page": 0, "pageSize": 1},
            headers=admin_auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["pageSize"] == 1
        assert len(data["content"]) <= 1
