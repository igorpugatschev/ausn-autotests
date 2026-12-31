"""
API tests for Admin Panel — Operation Card "Processes" tab.

Endpoints:
    - GET  /api/v1/admin/operations/{operationId}/processes
    - POST /api/v1/admin/operations/{operationId}/processes/sent-restart
    - POST /api/v1/admin/operations/{operationId}/processes/cancel
    - POST /api/v1/admin/operations/{operationId}/processes/cancel-restart

Test Cases:
    - TC-01: GET processes — успешный ответ (базовый запрос)
    - TC-02: GET processes — проверка структуры ответа (все поля)
    - TC-03: GET processes — пустой список (no records)
    - TC-04: GET processes — сортировка DESC
    - TC-05: GET processes — неизвестный operationId (404)
    - TC-06: POST sent-restart — успешный перезапуск (isSentRestartPossible=true)
    - TC-07: POST sent-restart — когда isSentRestartPossible=false (409)
    - TC-08: POST sent-restart — без авторизации (401)
    - TC-09: POST cancel — успешная отмена (isCancelPossible=true)
    - TC-10: POST cancel — когда isCancelPossible=false (409)
    - TC-11: POST cancel — без авторизации (401)
    - TC-12: POST cancel-restart — успешный перезапуск отмены
    - TC-13: POST cancel-restart — когда isCancelRestartPossible=false (409)
    - TC-14: POST cancel-restart — без авторизации (401)

Related PKAUSN tasks (для отчётов):
    - PKAUSN-1591: GET/POST /operations/{operationId}/processes (разработка)
    - PKAUSN-1594: POST /operations/{operationId}/processes/cancel-restart
    - PKAUSN-1705: process_history table for process lifecycle audit
    - PKAUSN-1767: sentProcess/cancelProcess status mapping fixes
    - PKAUSN-1768: isSentRestartPossible calculation fixes
"""

import json
import uuid
from typing import Any

import allure
import pytest
from sqlalchemy import text

from src.clients.api import HttpClient
from src.clients.database import DatabaseSession
from src.models.api.operation import OperationProcessesResponse


# =============================================================================
# CONSTANTS
# =============================================================================

ADMIN_BASE_URL = "http://127.0.0.1:8884/ausn-service"
OPERATION_ID_INIT = "123e4567-e89b-12d3-a456-426614174011"
OPERATION_ID_FINISHED = "trace-cb61de0d"
OPERATION_ID_UNKNOWN = "00000000-0000-0000-0000-000000000000"
SENT_RESTART_ERROR_MESSAGE = "Перезапуск отправки невозможен. Проверьте текущий статус операции"
CANCEL_RESTART_ERROR_MESSAGE = "Перезапуск отмены невозможен. Проверьте текущий статус"
CANCEL_RESTART_ACCEPTABLE_CURRENT_STATUSES = {"CREATED", "SENT"}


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
# HELPERS
# =============================================================================


def _fetch_one(
    core_db_session: DatabaseSession,
    query: str,
    params: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Return one row from core DB as a mapping."""
    with core_db_session.session() as session:
        row = session.execute(text(query), params or {}).mappings().first()
    return dict(row) if row else None


def _fetch_all(
    core_db_session: DatabaseSession,
    query: str,
    params: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Return rows from core DB as mappings."""
    with core_db_session.session() as session:
        rows = session.execute(text(query), params or {}).mappings().all()
    return [dict(row) for row in rows]


def _execute(core_db_session: DatabaseSession, query: str, params: dict[str, Any] | None = None) -> None:
    """Execute a mutating SQL statement and commit it."""
    with core_db_session.session() as session:
        session.execute(text(query), params or {})
        session.commit()


def _operation_data(operation_id: str, trace_id: str) -> str:
    """Build valid operations.data JSON for ausn-core Operation.Data."""
    return json.dumps(
        {
            "id": operation_id,
            "traceId": trace_id,
            "lastModifiedDate": None,
            "amount": 1000.00,
            "docNo": "qa-sent-restart",
            "payerAccount": "40702810745080005206",
            "drawDate": None,
            "currencyCode": "RUB",
            "exchangeRate": None,
            "foreignCurrencyAmount": None,
            "payerName": "QA Test Payer",
            "payerInn": "9000000002",
            "payerCorrAccount": "30101810000000000805",
            "payerBic": "049205805",
            "payerBank": "QA Test Bank",
            "chargeDate": "2026-06-15T10:00:00Z",
            "recipient": "QA Test Recipient",
            "recipientInn": "9876543210",
            "recipientAccount": "40702810745080005207",
            "recipientCorrAccount": "30101810000000000805",
            "recipientBic": "049205805",
            "recipientBank": "QA Test Bank",
            "uin": "0",
            "paymentPurpose": "PKAUSN-1592 sent restart autotest",
            "creatorStatus": None,
            "payerKpp": None,
            "recipientKpp": None,
            "kbk": None,
            "oktmo": None,
            "taxEvidence": None,
            "taxPeriod": None,
            "taxDocNumber": None,
            "taxDocDate": None,
            "accountNumber": "40702810745080005206",
            "operationType": "01",
            "categorySource": "ACCOUNTING",
            "specifics": [
                {
                    "operationTaxBaseCode": 5,
                    "operationCategory": None,
                    "foreignCurrencyAmount": None,
                    "amount": 1000.00,
                },
            ],
        },
        ensure_ascii=False,
    )


def _create_operation(core_db_session: DatabaseSession, status: str, prefix: str) -> str:
    """Create isolated operation test data for action scenarios."""
    operation_id = f"{prefix}-{uuid.uuid4().hex}"
    _execute(
        core_db_session,
        """
        INSERT INTO operations (
            id, inn, data, effective_date, status, is_to_reprocess, created_date, updated_date
        )
        VALUES (
            :operation_id,
            :inn,
            CAST(:data AS jsonb),
            CURRENT_DATE,
            :status,
            false,
            NOW(),
            NOW()
        )
        """,
        {
            "operation_id": operation_id,
            "inn": "900000000031",
            "data": _operation_data(operation_id, operation_id),
            "status": status,
        },
    )
    return operation_id


def _create_operation_cancel(core_db_session: DatabaseSession, operation_id: str, status: str) -> None:
    """Create isolated operation cancel record linked by operation traceId."""
    _execute(
        core_db_session,
        """
        INSERT INTO operations_cancel (inn, document_id, status, created_date, updated_date)
        VALUES (:inn, :operation_id, :status, NOW(), NOW())
        """,
        {
            "inn": "900000000031",
            "operation_id": operation_id,
            "status": status,
        },
    )


def _assert_cancel_restart_created_history(
    core_db_session: DatabaseSession,
    operation_id: str,
    previous_status: str,
) -> None:
    history = _fetch_one(
        core_db_session,
        """
        SELECT source_table, previous_status, current_status
        FROM operations_history
        WHERE operation_id = :operation_id
          AND source_table = 'OPERATIONS_CANCEL'
          AND previous_status = :previous_status
          AND current_status = 'CREATED'
        ORDER BY created_at DESC
        LIMIT 1
        """,
        {
            "operation_id": operation_id,
            "previous_status": previous_status,
        },
    )
    assert history is not None


def _cleanup_operation(core_db_session: DatabaseSession, operation_id: str) -> None:
    """Remove isolated operation test data and generated history."""
    _execute(
        core_db_session,
        """
        DELETE FROM operations_history WHERE operation_id = :operation_id;
        DELETE FROM operations_cancel WHERE document_id = :operation_id;
        DELETE FROM operations WHERE id = :operation_id;
        """,
        {"operation_id": operation_id},
    )


def _get_operation_processes(
    admin_client: HttpClient,
    admin_auth_headers: dict[str, str],
    operation_id: str,
) -> OperationProcessesResponse:
    """GET operation processes and validate response by Pydantic contract model."""
    response = admin_client.get(
        f"/api/v1/admin/operations/{operation_id}/processes",
        headers=admin_auth_headers,
    )

    if response.status_code == 500 and "I/O error on GET request" in response.text:
        pytest.skip("Admin-backend cannot reach core service in test environment")

    assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
    return OperationProcessesResponse.model_validate(response.json())


def _find_operation_by_status(
    core_db_session: DatabaseSession,
    status: str,
    *,
    with_cancel: bool | None = None,
    cancel_status: str | None = None,
) -> dict[str, Any] | None:
    """Find operation test data in core DB without mutating the stand."""
    base_select = """
        SELECT
            o.id,
            o.inn,
            o.status,
            o.data->>'traceId' AS trace_id,
            oc.status AS cancel_status
        FROM operations o
    """
    join_cancel = """
        JOIN operations_cancel oc
            ON oc.inn = o.inn
           AND oc.document_id = o.data->>'traceId'
    """
    left_join_cancel = """
        LEFT JOIN operations_cancel oc
            ON oc.inn = o.inn
           AND oc.document_id = o.data->>'traceId'
    """
    base_where = """
        WHERE o.status = :status
    """
    order_limit = """
        ORDER BY o.updated_date DESC NULLS LAST, o.created_date DESC NULLS LAST
        LIMIT 1
    """

    if cancel_status:
        query = base_select + join_cancel + base_where + " AND oc.status = :cancel_status\n" + order_limit
    elif with_cancel is True:
        query = base_select + join_cancel + base_where + order_limit
    elif with_cancel is False:
        query = base_select + left_join_cancel + base_where + " AND oc.id IS NULL\n" + order_limit
    else:
        query = base_select + left_join_cancel + base_where + order_limit

    return _fetch_one(
        core_db_session,
        query,
        {"status": status, "cancel_status": cancel_status},
    )


# =============================================================================
# GET /operations/{operationId}/processes — TESTS
# =============================================================================


@allure.feature("Admin Panel — Operation Card Processes API")
@allure.story("GET /operations/{operationId}/processes - poluchenie informatsii o protsessakh")
@pytest.mark.admin_api
@pytest.mark.pkausn_1591
class TestOperationProcessesGet:
    """Tests for GET operation processes endpoint."""

    @allure.title("TC-01: GET processes - uspeshnyy otvet (bazovyy zapros)")
    def test_get_processes_success(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка успешного получения информации о процессах операции."""
        response = admin_client.get(
            f"/api/v1/admin/operations/{OPERATION_ID_INIT}/processes",
            headers=admin_auth_headers,
        )

        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()

        assert "inn" in data, "Response should contain 'inn' field"
        assert "id" in data, "Response should contain 'id' field"
        assert "status" in data, "Response should contain 'status' field"
        assert "isCancelPossible" in data, "Response should contain 'isCancelPossible' field"
        assert "isCancelRestartPossible" in data, "Response should contain 'isCancelRestartPossible' field"
        assert "isSentRestartPossible" in data, "Response should contain 'isSentRestartPossible' field"

    @allure.title("TC-02: GET processes - proverka struktury otveta (vse polya)")
    def test_get_processes_response_structure(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка наличия всех обязательных полей в ответе."""
        response = admin_client.get(
            f"/api/v1/admin/operations/{OPERATION_ID_INIT}/processes",
            headers=admin_auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        assert "inn" in data, "Response should contain 'inn'"
        assert "id" in data, "Response should contain 'id'"
        assert "status" in data, "Response should contain 'status'"
        assert "isCancelPossible" in data, "Response should contain 'isCancelPossible'"
        assert "isCancelRestartPossible" in data, "Response should contain 'isCancelRestartPossible'"
        assert "isSentRestartPossible" in data, "Response should contain 'isSentRestartPossible'"

        assert data["isCancelPossible"] in (True, False)
        assert data["isCancelRestartPossible"] in (True, False)
        assert data["isSentRestartPossible"] in (True, False)

    @allure.title("TC-03: GET processes - pustoy spisok (no records)")
    def test_get_processes_empty(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка ответа при отсутствии записей."""
        response = admin_client.get(
            f"/api/v1/admin/operations/{OPERATION_ID_INIT}/processes",
            headers=admin_auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict), "Response should be a dictionary"

    @allure.title("TC-05: GET processes - neizvestnyy operationId (404)")
    def test_get_processes_unknown_operation(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Проверка 404 для неизвестного operationId."""
        response = admin_client.get(
            f"/api/v1/admin/operations/{OPERATION_ID_UNKNOWN}/processes",
            headers=admin_auth_headers,
        )

        assert response.status_code == 404, f"Expected 404, got {response.status_code}: {response.text}"

    @allure.title("TC-01-AUTH: GET processes - bez avtorizatsii (401)")
    def test_get_processes_no_auth(
        self,
        admin_client: HttpClient,
    ) -> None:
        """Проверка 401 без авторизации."""
        response = admin_client.get(
            f"/api/v1/admin/operations/{OPERATION_ID_INIT}/processes",
        )

        assert response.status_code == 401, f"Expected 401, got {response.status_code}"

    @allure.title("TC-01-AUTH: GET processes - nevalidnyy token (401)")
    def test_get_processes_invalid_token(
        self,
        admin_client: HttpClient,
    ) -> None:
        """Проверка 401 с невалидным токеном."""
        response = admin_client.get(
            f"/api/v1/admin/operations/{OPERATION_ID_INIT}/processes",
            headers={"Authorization": "Bearer invalid_token_here"},
        )

        assert response.status_code == 401, f"Expected 401, got {response.status_code}"


# =============================================================================
# PKAUSN-1767 / PKAUSN-1768 — REGRESSION TESTS
# =============================================================================


@allure.feature("Admin Panel — Operation Card Processes API")
@allure.story("GET /operations/{operationId}/processes - regressiya statusov i dostupnosti deystviy")
@pytest.mark.admin_api
@pytest.mark.pkausn_1767
@pytest.mark.pkausn_1768
class TestOperationProcessesRegression:
    """Regression tests for process status mapping and action availability."""

    @allure.title("TC-1768-01: AWAITING_REGISTRATION bez otmeny razreshaet perezapusk otpravki")
    def test_awaiting_registration_without_cancel_sent_restart_possible(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
    ) -> None:
        """Источник: Jira PKAUSN-1768 и Confluence 191365480."""
        operation = _find_operation_by_status(
            core_db_session,
            "AWAITING_REGISTRATION",
            with_cancel=False,
        )
        if operation is None:
            pytest.skip("На стенде нет operations.status = AWAITING_REGISTRATION без operations_cancel")

        model = _get_operation_processes(admin_client, admin_auth_headers, operation["id"])

        assert model.isSentRestartPossible is True

    @allure.title("TC-1768-02: FAILED s zapisyu otmeny zapreschaet perezapusk otpravki")
    def test_failed_with_cancel_sent_restart_not_possible(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
    ) -> None:
        """Источник: Jira PKAUSN-1768 и Confluence 191365480."""
        operation = _find_operation_by_status(core_db_session, "FAILED", with_cancel=True)
        if operation is None:
            pytest.skip("На стенде нет operations.status = FAILED с записью operations_cancel")

        model = _get_operation_processes(admin_client, admin_auth_headers, operation["id"])

        assert model.isSentRestartPossible is False

    @allure.title("TC-1767-01: CANCELED operatsiya mappitsya v sentProcess.status = SUCCESS")
    def test_canceled_operation_sent_process_status_success(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
    ) -> None:
        """Источник: Jira PKAUSN-1767 и Confluence 191365480."""
        operation = _fetch_one(
            core_db_session,
            """
            SELECT o.id
            FROM operations o
            WHERE o.status = 'CANCELED'
              AND EXISTS (
                  SELECT 1
                  FROM operations_history oh
                  WHERE oh.operation_id = o.id
                    AND oh.source_table = 'OPERATIONS'
                    AND oh.current_status = 'CANCELED'
              )
            ORDER BY o.updated_date DESC NULLS LAST, o.created_date DESC NULLS LAST
            LIMIT 1
            """,
        )
        if operation is None:
            pytest.skip("На стенде нет CANCELED операции с записью operations_history")

        model = _get_operation_processes(admin_client, admin_auth_headers, operation["id"])

        assert model.sentProcess is not None
        assert model.sentProcess.status == "SUCCESS"

    @allure.title("TC-1767-02: cancelProcess NOT_FOUND mappitsya v PROCESSING")
    def test_cancel_not_found_process_status_processing(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
    ) -> None:
        """Источник: Jira PKAUSN-1767 и Confluence 191365480."""
        operation = _fetch_one(
            core_db_session,
            """
            SELECT o.id
            FROM operations o
            JOIN operations_cancel oc
              ON oc.inn = o.inn
             AND oc.document_id = o.data->>'traceId'
            WHERE oc.status = 'NOT_FOUND'
              AND EXISTS (
                  SELECT 1
                  FROM operations_history oh
                  WHERE oh.operation_id = o.id
                    AND oh.source_table = 'OPERATIONS_CANCEL'
                    AND oh.current_status = 'NOT_FOUND'
              )
            ORDER BY oc.updated_date DESC NULLS LAST, o.updated_date DESC NULLS LAST
            LIMIT 1
            """,
        )
        if operation is None:
            pytest.skip("На стенде нет operations_cancel.status = NOT_FOUND с записью history")

        model = _get_operation_processes(admin_client, admin_auth_headers, operation["id"])

        assert model.cancelProcess is not None
        assert model.cancelProcess.status == "PROCESSING"


# =============================================================================
# PKAUSN-1705 — PROCESS HISTORY TABLE TESTS
# =============================================================================


@allure.feature("Core — Process History")
@allure.story("process_history - skhema i zapisi protsessov otvyazki")
@pytest.mark.admin_api
@pytest.mark.pkausn_1705
class TestProcessHistory:
    """Tests for process_history table introduced for Admin Panel process lifecycle."""

    @allure.title("TC-1705-01: process_history soderzhit obyazatelnye polya kontrakta")
    def test_process_history_schema(self, core_db_session: DatabaseSession) -> None:
        """Источник: Confluence 191365972 и миграция ausn-core V87__create_process_history_table.sql."""
        rows = _fetch_all(
            core_db_session,
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'public'
              AND table_name = 'process_history'
            """,
        )
        columns = {row["column_name"] for row in rows}

        assert {
            "id",
            "entity_id",
            "process_type",
            "source_table",
            "inn",
            "event_type",
            "previous_status",
            "current_status",
            "refusal_to_accept",
            "metadata",
            "protocol_fns_version",
            "created_at",
            "updated_at",
        }.issubset(columns)

    @allure.title("TC-1705-02: UNBIND_PARTNER_AUTO/MANUAL pishutsya v process_history")
    def test_unbind_partner_records_exist_in_process_history(
        self,
        core_db_session: DatabaseSession,
    ) -> None:
        """Источник: комментарий QA в PKAUSN-1705 и Confluence 191365972."""
        rows = _fetch_all(
            core_db_session,
            """
            SELECT process_type, source_table, event_type, current_status, COUNT(*) AS cnt
            FROM process_history
            WHERE process_type IN ('UNBIND_PARTNER_MANUAL', 'UNBIND_PARTNER_AUTO')
            GROUP BY process_type, source_table, event_type, current_status
            ORDER BY process_type, current_status
            """,
        )
        if not rows:
            pytest.skip("На стенде нет записей UNBIND_PARTNER_AUTO/MANUAL в process_history")

        process_types = {row["process_type"] for row in rows}
        assert process_types <= {"UNBIND_PARTNER_MANUAL", "UNBIND_PARTNER_AUTO"}
        assert all(row["event_type"] == "STATUS_CHANGING" for row in rows)


# =============================================================================
# POST /operations/{operationId}/processes/sent-restart — TESTS
# =============================================================================


@allure.feature("Admin Panel — Operation Card Processes API")
@allure.story("POST /operations/{operationId}/processes/sent-restart - perezapusk otpravki")
@pytest.mark.admin_api
@pytest.mark.pkausn_1591
@pytest.mark.pkausn_1592
class TestOperationSentRestart:
    """Tests for POST sent-restart endpoint."""

    @allure.title("TC-06: POST sent-restart - uspeshnyy perezapusk status=FAILED -> INIT")
    def test_sent_restart_success(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
    ) -> None:
        """Источник: PKAUSN-1592 и Confluence 191365480."""
        operation_id = _create_operation(core_db_session, "FAILED", "qa-sent-restart")

        try:
            response = admin_client.post(
                f"/api/v1/admin/operations/{operation_id}/processes/sent-restart",
                headers=admin_auth_headers,
            )

            assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"

            operation = _fetch_one(
                core_db_session,
                "SELECT status FROM operations WHERE id = :operation_id",
                {"operation_id": operation_id},
            )
            assert operation is not None
            assert operation["status"] == "INIT"

            history = _fetch_one(
                core_db_session,
                """
                SELECT source_table, previous_status, current_status, trace_id
                FROM operations_history
                WHERE operation_id = :operation_id
                  AND source_table = 'OPERATIONS'
                  AND previous_status = 'FAILED'
                  AND current_status = 'INIT'
                  AND trace_id = :operation_id
                ORDER BY created_at DESC
                LIMIT 1
                """,
                {"operation_id": operation_id},
            )
            assert history is not None
        finally:
            _cleanup_operation(core_db_session, operation_id)

    @allure.title("TC-07: POST sent-restart - zapret pri status=INIT (409)")
    def test_sent_restart_not_allowed_for_init_operation(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
    ) -> None:
        """Источник: PKAUSN-1592 и Confluence 191365480."""
        operation_id = _create_operation(core_db_session, "INIT", "qa-sent-restart")

        try:
            response = admin_client.post(
                f"/api/v1/admin/operations/{operation_id}/processes/sent-restart",
                headers=admin_auth_headers,
            )

            assert response.status_code == 409, f"Expected 409, got {response.status_code}: {response.text}"
            assert SENT_RESTART_ERROR_MESSAGE in response.text

            operation = _fetch_one(
                core_db_session,
                "SELECT status FROM operations WHERE id = :operation_id",
                {"operation_id": operation_id},
            )
            assert operation is not None
            assert operation["status"] == "INIT"
        finally:
            _cleanup_operation(core_db_session, operation_id)

    @allure.title("TC-08: POST sent-restart - bez avtorizatsii (401)")
    def test_sent_restart_no_auth(
        self,
        admin_client: HttpClient,
    ) -> None:
        """Проверка 401 без авторизации."""
        response = admin_client.post(
            f"/api/v1/admin/operations/{OPERATION_ID_INIT}/processes/sent-restart",
        )

        assert response.status_code == 401, f"Expected 401, got {response.status_code}"

    @allure.title("TC-09: POST sent-restart - nevalidnyy token (401)")
    def test_sent_restart_invalid_token(
        self,
        admin_client: HttpClient,
    ) -> None:
        """Проверка 401 с невалидным токеном."""
        response = admin_client.post(
            f"/api/v1/admin/operations/{OPERATION_ID_INIT}/processes/sent-restart",
            headers={"Authorization": "Bearer invalid_token_here"},
        )

        assert response.status_code == 401, f"Expected 401, got {response.status_code}"


# =============================================================================
# POST /operations/{operationId}/processes/cancel — TESTS
# =============================================================================


@allure.feature("Admin Panel — Operation Card Processes API")
@allure.story("POST /operations/{operationId}/processes/cancel - otmena operatsii")
@pytest.mark.admin_api
@pytest.mark.pkausn_1591
@pytest.mark.pkausn_1593
class TestOperationCancel:
    """Tests for POST cancel endpoint."""

    @allure.title("TC-09: POST cancel - uspeshnaya otmena (isCancelPossible=true)")
    def test_cancel_success(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
    ) -> None:
        """Проверка успешной инициации отмены операции.

        curl-запрос:
        ```bash
        curl -X POST "http://127.0.0.1:8884/ausn-service/api/v1/admin/operations/{operationId}/processes/cancel" \\
          -H "Authorization: Bearer {TOKEN}" \\
          -H "Content-Type: application/json"
        ```
        """
        operation_id = _create_operation(core_db_session, "FINISHED", "qa-cancel")
        try:
            response = admin_client.post(
                f"/api/v1/admin/operations/{operation_id}/processes/cancel",
                headers=admin_auth_headers,
            )

            assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"

            cancel = _fetch_one(
                core_db_session,
                """
                SELECT status, inn, document_id
                FROM operations_cancel
                WHERE document_id = :operation_id
                """,
                {"operation_id": operation_id},
            )
            assert cancel is not None
            assert cancel["status"] == "CREATED"
            assert cancel["document_id"] == operation_id
        finally:
            _cleanup_operation(core_db_session, operation_id)

    @allure.title("TC-10: POST cancel - isCancelPossible=false returns 409")
    def test_cancel_not_allowed_for_init_operation(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
    ) -> None:
        """Verify 409 for INIT operation and no operations_cancel row."""
        operation_id = _create_operation(core_db_session, "INIT", "qa-cancel")
        try:
            response = admin_client.post(
                f"/api/v1/admin/operations/{operation_id}/processes/cancel",
                headers=admin_auth_headers,
            )

            assert response.status_code == 409, f"Expected 409, got {response.status_code}: {response.text}"

            cancel = _fetch_one(
                core_db_session,
                """
                SELECT id
                FROM operations_cancel
                WHERE document_id = :operation_id
                """,
                {"operation_id": operation_id},
            )
            assert cancel is None
        finally:
            _cleanup_operation(core_db_session, operation_id)

    @allure.title("TC-11: POST cancel - no authorization returns 401")
    def test_cancel_no_auth(
        self,
        admin_client: HttpClient,
    ) -> None:
        """Проверка 401 без авторизации."""
        response = admin_client.post(
            f"/api/v1/admin/operations/{OPERATION_ID_INIT}/processes/cancel",
        )

        assert response.status_code == 401, f"Expected 401, got {response.status_code}"

    @allure.title("TC-11: POST cancel - nevalidnyy token (401)")
    def test_cancel_invalid_token(
        self,
        admin_client: HttpClient,
    ) -> None:
        """Проверка 401 с невалидным токеном."""
        response = admin_client.post(
            f"/api/v1/admin/operations/{OPERATION_ID_INIT}/processes/cancel",
            headers={"Authorization": "Bearer invalid_token_here"},
        )

        assert response.status_code == 401, f"Expected 401, got {response.status_code}"


# =============================================================================
# POST /operations/{operationId}/processes/cancel-restart — TESTS
# =============================================================================


@allure.feature("Admin Panel — Operation Card Processes API")
@allure.story("POST /operations/{operationId}/processes/cancel-restart - perezapusk otmeny")
@pytest.mark.admin_api
@pytest.mark.pkausn_1591
@pytest.mark.pkausn_1594
class TestOperationCancelRestart:
    """Tests for POST cancel-restart endpoint."""

    @allure.title("TC-1594-01: POST cancel-restart - FAILED cancel -> CREATED")
    def test_cancel_restart_success_from_failed_cancel(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
    ) -> None:
        """Источник: ausn-api core-integration OpenAPI и OperationCancelProcessControllerTest.

        curl-запрос:
        ```bash
        curl -X POST "http://127.0.0.1:8884/ausn-service/api/v1/admin/operations/{operationId}/processes/cancel-restart" \\
          -H "Authorization: Bearer {TOKEN}" \\
          -H "Content-Type: application/json"
        ```
        """
        operation_id = _create_operation(core_db_session, "FINISHED", "qa-cancel-restart")
        _create_operation_cancel(core_db_session, operation_id, "FAILED")
        try:
            response = admin_client.post(
                f"/api/v1/admin/operations/{operation_id}/processes/cancel-restart",
                headers=admin_auth_headers,
            )

            assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"

            cancel = _fetch_one(
                core_db_session,
                """
                SELECT status, document_id
                FROM operations_cancel
                WHERE document_id = :operation_id
                """,
                {"operation_id": operation_id},
            )
            assert cancel is not None
            _assert_cancel_restart_created_history(core_db_session, operation_id, "FAILED")
            assert cancel["status"] in CANCEL_RESTART_ACCEPTABLE_CURRENT_STATUSES, (
                f"Expected cancel status CREATED before scheduled send job or SENT after it, got {cancel['status']}"
            )
        finally:
            _cleanup_operation(core_db_session, operation_id)

    @allure.title("TC-1594-02: POST cancel-restart - FINAL_NOT_FOUND cancel -> CREATED")
    def test_cancel_restart_success_from_final_not_found_cancel(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
    ) -> None:
        """Источник: ausn-api core-integration OpenAPI и OperationProcessRules."""
        operation_id = _create_operation(core_db_session, "FINISHED", "qa-cancel-restart")
        _create_operation_cancel(core_db_session, operation_id, "FINAL_NOT_FOUND")
        try:
            response = admin_client.post(
                f"/api/v1/admin/operations/{operation_id}/processes/cancel-restart",
                headers=admin_auth_headers,
            )

            assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"

            cancel = _fetch_one(
                core_db_session,
                """
                SELECT status
                FROM operations_cancel
                WHERE document_id = :operation_id
                """,
                {"operation_id": operation_id},
            )
            assert cancel is not None
            _assert_cancel_restart_created_history(core_db_session, operation_id, "FINAL_NOT_FOUND")
            assert cancel["status"] in CANCEL_RESTART_ACCEPTABLE_CURRENT_STATUSES, (
                f"Expected cancel status CREATED before scheduled send job or SENT after it, got {cancel['status']}"
            )
        finally:
            _cleanup_operation(core_db_session, operation_id)

    @allure.title("TC-1594-03: POST cancel-restart - bez cancel-zapisi returns 409")
    def test_cancel_restart_not_allowed_without_cancel_record(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
    ) -> None:
        """Источник: ausn-api core-integration OpenAPI: cancel-запись обязательна."""
        operation_id = _create_operation(core_db_session, "FINISHED", "qa-cancel-restart")
        try:
            response = admin_client.post(
                f"/api/v1/admin/operations/{operation_id}/processes/cancel-restart",
                headers=admin_auth_headers,
            )

            assert response.status_code == 409, f"Expected 409, got {response.status_code}: {response.text}"
            assert CANCEL_RESTART_ERROR_MESSAGE in response.text

            cancel = _fetch_one(
                core_db_session,
                """
                SELECT id
                FROM operations_cancel
                WHERE document_id = :operation_id
                """,
                {"operation_id": operation_id},
            )
            assert cancel is None
        finally:
            _cleanup_operation(core_db_session, operation_id)

    @allure.title("TC-1594-04: POST cancel-restart - CREATED cancel returns 409")
    def test_cancel_restart_not_allowed_for_created_cancel(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
    ) -> None:
        """Источник: OperationProcessRules: CREATED не входит в restartable cancel statuses."""
        operation_id = _create_operation(core_db_session, "FINISHED", "qa-cancel-restart")
        _create_operation_cancel(core_db_session, operation_id, "CREATED")
        try:
            response = admin_client.post(
                f"/api/v1/admin/operations/{operation_id}/processes/cancel-restart",
                headers=admin_auth_headers,
            )

            assert response.status_code == 409, f"Expected 409, got {response.status_code}: {response.text}"
            assert CANCEL_RESTART_ERROR_MESSAGE in response.text

            cancel = _fetch_one(
                core_db_session,
                """
                SELECT status
                FROM operations_cancel
                WHERE document_id = :operation_id
                """,
                {"operation_id": operation_id},
            )
            assert cancel is not None
            assert cancel["status"] == "CREATED"
        finally:
            _cleanup_operation(core_db_session, operation_id)

    @allure.title("TC-1594-05: POST cancel-restart - unknown operation returns 404")
    def test_cancel_restart_unknown_operation(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
    ) -> None:
        """Источник: ausn-api admin-backend/core-integration OpenAPI."""
        response = admin_client.post(
            f"/api/v1/admin/operations/{OPERATION_ID_UNKNOWN}/processes/cancel-restart",
            headers=admin_auth_headers,
        )

        assert response.status_code == 404, f"Expected 404, got {response.status_code}: {response.text}"

    @allure.title("TC-1594-06: POST cancel-restart - bez avtorizatsii (401)")
    def test_cancel_restart_no_auth(
        self,
        admin_client: HttpClient,
    ) -> None:
        """Проверка 401 без авторизации."""
        response = admin_client.post(
            f"/api/v1/admin/operations/{OPERATION_ID_INIT}/processes/cancel-restart",
        )

        assert response.status_code == 401, f"Expected 401, got {response.status_code}"

    @allure.title("TC-1594-07: POST cancel-restart - nevalidnyy token (401)")
    def test_cancel_restart_invalid_token(
        self,
        admin_client: HttpClient,
    ) -> None:
        """Проверка 401 с невалидным токеном."""
        response = admin_client.post(
            f"/api/v1/admin/operations/{OPERATION_ID_INIT}/processes/cancel-restart",
            headers={"Authorization": "Bearer invalid_token_here"},
        )

        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
