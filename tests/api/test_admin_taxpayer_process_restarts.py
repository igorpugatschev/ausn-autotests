"""
API tests for Admin Panel taxpayer process restarts.

Contract sources:
    - PKAUSN-1663 / GitLab ausn-core MR !586:
      POST /api/v1/admin/taxpayers/{inn}/processes/tax-object-change-cancel/restart
    - PKAUSN-1666 / GitLab ausn-core MR !589:
      POST /api/v1/admin/taxpayers/{inn}/processes/possibility-check/restart
    - PKAUSN-1664 / Jira, Confluence 8.3.2 v16, ausn-core commit 387020f7
      and TaxObjectChangeCancelRestartControllerTest:
      validation contract for tax-object-change-cancel restart.
    - PKAUSN-1815 / GitLab ausn-core MR !591:
      GET /api/v1/admin/taxpayers/{inn}/processes/possibility-check must not expose internal FNS details.
"""

import json
import os
import re
import uuid
from typing import Any

import allure
import pytest
from sqlalchemy import text

from src.clients.api import HttpClient
from src.clients.database import DatabaseSession


ADMIN_BASE_URL = "http://127.0.0.1:8884/ausn-service"
FNS_UNAVAILABLE_MESSAGE = "Сервис ФНС временно недоступен. Попробуйте повторить операцию позже."
INTERNAL_INFO_MARKERS = ("gnivc.ru", "FnsClient#", "FnsAuthClient#")


@pytest.fixture
def admin_client() -> HttpClient:
    """HTTP client for admin-backend."""
    client = HttpClient(base_url=ADMIN_BASE_URL)
    yield client
    client.close()


def _fetch_one(
    core_db_session: DatabaseSession,
    query: str,
    params: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    with core_db_session.session() as session:
        row = session.execute(text(query), params or {}).mappings().first()
    return dict(row) if row else None


def _fetch_all(
    core_db_session: DatabaseSession,
    query: str,
    params: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    with core_db_session.session() as session:
        rows = session.execute(text(query), params or {}).mappings().all()
    return [dict(row) for row in rows]


def _execute(core_db_session: DatabaseSession, query: str, params: dict[str, Any] | None = None) -> None:
    with core_db_session.session() as session:
        session.execute(text(query), params or {})
        session.commit()


def _test_inn(prefix: str) -> str:
    """Return a unique 12-digit INN-like value with a task-specific prefix."""
    return f"{prefix}{uuid.uuid4().int % 100_000_000:08d}"


def _synthetic_valid_inn() -> str:
    """Return a random valid 12-digit INN that is overwhelmingly unlikely to exist."""
    digits = [9, 9, *[int(char) for char in f"{uuid.uuid4().int % 100_000_000:08d}"]]
    first_checksum = (
        sum(weight * digit for weight, digit in zip((7, 2, 4, 10, 3, 5, 9, 4, 6, 8), digits, strict=True)) % 11 % 10
    )
    digits.append(first_checksum)
    second_checksum = (
        sum(weight * digit for weight, digit in zip((3, 7, 2, 4, 10, 3, 5, 9, 4, 6, 8), digits, strict=True)) % 11 % 10
    )
    return "".join(str(digit) for digit in (*digits, second_checksum))


def _cleanup_test_data(core_db_session: DatabaseSession, inn: str) -> None:
    _execute(
        core_db_session,
        """
        DELETE FROM process_history WHERE inn = :inn;
        DELETE FROM possibility_taxpayer_process WHERE inn = :inn;
        DELETE FROM cancel_document WHERE inn = :inn;
        DELETE FROM change_tax_regime_process WHERE inn = :inn;
        DELETE FROM taxpayer_status WHERE inn = :inn;
        DELETE FROM profiles WHERE inn = :inn;
        """,
        {"inn": inn},
    )


def _insert_profile(
    core_db_session: DatabaseSession,
    inn: str,
    *,
    registration_status: str = "AUSN_CLIENT",
) -> None:
    _execute(
        core_db_session,
        """
        INSERT INTO profiles(
            inn,
            permission,
            registration_status,
            bind_partner_status,
            bind_partner_attempts,
            bind_partner_date,
            created_date,
            updated_date
        )
        VALUES (
            :inn,
            'DEFAULT',
            :registration_status,
            'BIND',
            0,
            NOW(),
            NOW(),
            NOW()
        )
        ON CONFLICT (inn) DO UPDATE
        SET registration_status = EXCLUDED.registration_status,
            updated_date = NOW();
        """,
        {"inn": inn, "registration_status": registration_status},
    )


def _insert_possibility_process(
    core_db_session: DatabaseSession,
    *,
    inn: str,
    process_id: str,
    status: str,
    stage: str,
    refusal_description: str | None = None,
    updated_expr: str = "NOW()",
) -> None:
    allowed_updated_expressions = {"NOW()", "NOW() - INTERVAL '1 day'"}
    if updated_expr not in allowed_updated_expressions:
        raise ValueError(f"Unsupported timestamp expression: {updated_expr}")

    refusal_json = None
    if refusal_description is not None:
        refusal_json = json.dumps(
            [{"reasonCode": "CONNECTION_ERROR", "reasonDescription": refusal_description}],
            ensure_ascii=False,
        )

    # updated_expr is restricted to the fixed SQL expressions above.
    query = f"""
        INSERT INTO possibility_taxpayer_process(
            id,
            inn,
            ul_information,
            ip_information,
            status,
            stage,
            expected_registration_date,
            possible_registration_next_month_date_list,
            possible_registration_next_year_date,
            taxpayer_fns_registration_date,
            violations,
            refusal_to_accept,
            created_date,
            updated_date
        )
        VALUES (
            :process_id,
            :inn,
            NULL,
            NULL,
            :status,
            :stage,
            NULL,
            NULL,
            NULL,
            NULL,
            NULL,
            CAST(:refusal_json AS jsonb),
            {updated_expr},
            {updated_expr}
        );
        """  # noqa: S608
    _execute(
        core_db_session,
        query,
        {
            "process_id": process_id,
            "inn": inn,
            "status": status,
            "stage": stage,
            "refusal_json": refusal_json,
        },
    )


def _insert_change_tax_regime_process(
    core_db_session: DatabaseSession,
    *,
    inn: str,
    outer_id: str,
    status: str,
    refusal_description: str | None = None,
    updated_expr: str = "NOW()",
) -> None:
    allowed_updated_expressions = {"NOW()", "NOW() - INTERVAL '1 day'"}
    if updated_expr not in allowed_updated_expressions:
        raise ValueError(f"Unsupported timestamp expression: {updated_expr}")

    refusal_json = None
    if refusal_description is not None:
        refusal_json = json.dumps(
            [{"reasonCode": "CONNECTION_ERROR", "reasonDescription": refusal_description}],
            ensure_ascii=False,
        )

    # updated_expr is restricted to the fixed SQL expressions above.
    query = f"""
        INSERT INTO change_tax_regime_process(
            inn,
            outer_id,
            status,
            request_id,
            refusal_to_accept,
            created_date,
            updated_date
        )
        VALUES (
            :inn,
            :outer_id,
            :status,
            :request_id,
            CAST(:refusal_json AS jsonb),
            {updated_expr},
            {updated_expr}
        );
        """  # noqa: S608
    _execute(
        core_db_session,
        query,
        {
            "inn": inn,
            "outer_id": outer_id,
            "status": status,
            "request_id": f"qa-{outer_id}",
            "refusal_json": refusal_json,
        },
    )


def _insert_cancel_document(
    core_db_session: DatabaseSession,
    *,
    cancel_id: str,
    inn: str,
    document_id: str,
    status: str,
    updated_expr: str = "NOW()",
) -> None:
    allowed_updated_expressions = {"NOW()", "NOW() - INTERVAL '1 day'"}
    if updated_expr not in allowed_updated_expressions:
        raise ValueError(f"Unsupported timestamp expression: {updated_expr}")

    # updated_expr is restricted to the fixed SQL expressions above.
    query = f"""
        INSERT INTO cancel_document(
            id,
            inn,
            cancel_request_date,
            document_id,
            type,
            status,
            created_date,
            updated_date
        )
        VALUES (
            :cancel_id,
            :inn,
            {updated_expr},
            :document_id,
            'CHANGE_TAX_REGIME',
            :status,
            {updated_expr},
            {updated_expr}
        );
        """  # noqa: S608
    _execute(
        core_db_session,
        query,
        {
            "cancel_id": cancel_id,
            "inn": inn,
            "document_id": document_id,
            "status": status,
        },
    )


def _extract_possibility_processes(response_body: dict[str, Any]) -> list[dict[str, Any]]:
    """Support both current core DTO (`processes`) and OpenAPI draft (`process`)."""
    processes = response_body.get("processes", response_body.get("process", []))
    assert isinstance(processes, list), "Possibility-check response must contain process list"
    return processes


def _extract_processes(response_body: dict[str, Any], feature_name: str) -> list[dict[str, Any]]:
    processes = response_body.get("processes", response_body.get("process", []))
    assert isinstance(processes, list), f"{feature_name} response must contain process list"
    return processes


FAULTSTRING_DESCRIPTION = (
    "[500 Server Error] during [POST] to "
    "[https://openapi-test.gnivc.ru:8090/open-api/ais3/UsnOnlineService/0.1] "
    "[FnsClient#sendMessageRequest(SendMessageRequest)]: "
    '[<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">'
    "<soap:Body><soap:Fault><faultcode>soap:Server</faultcode>"
    "<faultstring>Превышен общий дневной лимит запросов, приложением "
    "abf4cc7e-fb2a-42fe-9982-fba06189ed66</faultstring>"
    "</soap:Fault></soap:Body></soap:Envelope>]"
)
FAULTSTRING_TEXT = "Превышен общий дневной лимит запросов, приложением abf4cc7e-fb2a-42fe-9982-fba06189ed66"


@allure.feature("Admin Panel — Taxpayer Processes")
@allure.story("POST bind and unbind restart validation")
@pytest.mark.admin_api
class TestPartnerProcessRestartValidation:
    """Safe negative coverage for partner process restarts without a taxpayer."""

    @pytest.mark.parametrize("process_type", ["bind", "unbind"])
    @pytest.mark.skipif(
        os.getenv("RUN_ADMIN_PROCESS_RESTART_TESTS") != "1",
        reason=("Requires explicit admin-process-restart approval: set RUN_ADMIN_PROCESS_RESTART_TESTS=1"),
    )
    def test_restart_returns_404_for_unknown_taxpayer(
        self,
        process_type: str,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
    ) -> None:
        """OpenAPI and core controller tests require 404 for an unknown taxpayer."""
        inn = _synthetic_valid_inn()
        profile = _fetch_one(core_db_session, "SELECT inn FROM profiles WHERE inn = :inn", {"inn": inn})
        if profile is not None:
            pytest.skip("Random synthetic INN unexpectedly exists in profiles; refusing a state-changing restart")

        response = admin_client.post(
            f"/api/v1/admin/taxpayers/{inn}/processes/{process_type}/restart",
            headers=admin_auth_headers,
        )

        assert response.status_code == 404, f"Expected 404, got {response.status_code}: {response.text}"


@allure.feature("Admin Panel - Taxpayer Processes")
@allure.story("POST possibility-check restart")
@pytest.mark.admin_api
@pytest.mark.pkausn_1666
class TestPossibilityCheckRestart:
    """Regression coverage for PKAUSN-1666."""

    @allure.title("PKAUSN-1666: possibility-check restart returns 409 when process is already active")
    def test_possibility_check_restart_rejects_active_process(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
    ) -> None:
        """Источник: Jira PKAUSN-1666, GitLab ausn-core MR !589."""
        inn = _test_inn("1666")
        _cleanup_test_data(core_db_session, inn)
        _insert_profile(core_db_session, inn)
        _insert_possibility_process(
            core_db_session,
            inn=inn,
            process_id=f"qa-pc-active-{uuid.uuid4().hex}",
            status="PROCESSING",
            stage="STATUS_PROCESSING",
        )
        _insert_possibility_process(
            core_db_session,
            inn=inn,
            process_id=f"qa-pc-error-{uuid.uuid4().hex}",
            status="ERROR",
            stage="FAILED",
            refusal_description="Old FNS error",
            updated_expr="NOW() - INTERVAL '1 day'",
        )

        try:
            response = admin_client.post(
                f"/api/v1/admin/taxpayers/{inn}/processes/possibility-check/restart",
                headers=admin_auth_headers,
            )

            assert response.status_code == 409, f"Expected 409, got {response.status_code}: {response.text}"
            assert "already in progress" in response.text or "ACTION_NOT_ALLOWED" in response.text

            new_process = _fetch_one(
                core_db_session,
                """
                SELECT id
                FROM possibility_taxpayer_process
                WHERE inn = :inn
                  AND status = 'INIT'
                LIMIT 1
                """,
                {"inn": inn},
            )
            assert new_process is None
        finally:
            _cleanup_test_data(core_db_session, inn)


@allure.feature("Admin Panel - Taxpayer Processes")
@allure.story("GET tax-object-change security")
@pytest.mark.admin_api
@pytest.mark.pkausn_1662
class TestTaxObjectChangeInternalInfo:
    """Regression coverage for PKAUSN-1662."""

    @allure.title("PKAUSN-1662: tax-object-change GET returns faultstring without internal FNS details")
    def test_tax_object_change_get_returns_faultstring_only(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
    ) -> None:
        """Источник: Jira PKAUSN-1662, GitLab ausn-core MR !583, local ausn-core controller test."""
        inn = _test_inn("1662")
        outer_id = f"qa-toc-mask-{uuid.uuid4()}"
        _cleanup_test_data(core_db_session, inn)
        _insert_profile(core_db_session, inn)
        _insert_change_tax_regime_process(
            core_db_session,
            inn=inn,
            outer_id=outer_id,
            status="ERROR",
            refusal_description=FAULTSTRING_DESCRIPTION,
        )

        try:
            response = admin_client.get(
                f"/api/v1/admin/taxpayers/{inn}/processes/tax-object-change",
                headers=admin_auth_headers,
            )

            assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
            processes = _extract_processes(response.json(), "Tax-object-change")
            assert len(processes) == 1
            process = processes[0]
            refusal_to_accept = process.get("refusalToAccept")

            assert refusal_to_accept, "ERROR process must include client-safe refusalToAccept"
            refusal = refusal_to_accept[0]
            assert refusal["reasonCode"] == "CONNECTION_ERROR"
            assert refusal["reasonDescription"] == FAULTSTRING_TEXT
            exposed_text = str(refusal)
            assert not any(
                re.search(re.escape(marker), exposed_text, re.IGNORECASE) for marker in INTERNAL_INFO_MARKERS
            )
        finally:
            _cleanup_test_data(core_db_session, inn)


@allure.feature("Admin Panel — Taxpayer Processes")
@allure.story("POST tax-object-change-cancel restart")
@pytest.mark.admin_api
@pytest.mark.pkausn_1663
class TestTaxObjectChangeCancelRestart:
    """Regression coverage for PKAUSN-1663."""

    @allure.title("PKAUSN-1663: tax-object-change-cancel restart returns 409 for fresh PROCESSING")
    def test_tax_object_change_cancel_restart_rejects_fresh_processing(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
    ) -> None:
        """Источник: Jira PKAUSN-1663, GitLab ausn-core MR !586."""
        inn = _test_inn("1663")
        outer_id = f"qa-toc-fresh-{uuid.uuid4()}"
        _cleanup_test_data(core_db_session, inn)
        _insert_profile(core_db_session, inn)
        _insert_change_tax_regime_process(
            core_db_session,
            inn=inn,
            outer_id=outer_id,
            status="PROCESSING",
        )

        try:
            response = admin_client.post(
                f"/api/v1/admin/taxpayers/{inn}/processes/tax-object-change-cancel/restart",
                headers=admin_auth_headers,
            )

            assert response.status_code == 409, f"Expected 409, got {response.status_code}: {response.text}"

            process_count = _fetch_one(
                core_db_session,
                "SELECT COUNT(*) AS count FROM change_tax_regime_process WHERE inn = :inn",
                {"inn": inn},
            )
            assert process_count is not None
            assert process_count["count"] == 1
        finally:
            _cleanup_test_data(core_db_session, inn)


@allure.feature("Admin Panel — Taxpayer Processes")
@allure.story("POST tax-object-change-cancel restart validation")
@pytest.mark.admin_api
@pytest.mark.pkausn_1664
class TestTaxObjectChangeCancelRestartValidation:
    """Safe negative regression coverage for PKAUSN-1664."""

    @allure.title("PKAUSN-1664: restart returns 404 when tax-object-change process is absent")
    def test_restart_returns_404_without_process(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
    ) -> None:
        inn = _test_inn("1664")
        _cleanup_test_data(core_db_session, inn)

        try:
            response = admin_client.post(
                f"/api/v1/admin/taxpayers/{inn}/processes/tax-object-change-cancel/restart",
                headers=admin_auth_headers,
            )

            assert response.status_code == 404, f"Expected 404, got {response.status_code}: {response.text}"
        finally:
            _cleanup_test_data(core_db_session, inn)

    @allure.title("PKAUSN-1664: restart returns 409 for ERROR process without cancel document")
    def test_restart_returns_409_for_error_process_without_cancel(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
    ) -> None:
        inn = _test_inn("1664")
        outer_id = f"qa-toc-no-cancel-{uuid.uuid4()}"
        _cleanup_test_data(core_db_session, inn)
        _insert_profile(core_db_session, inn)
        _insert_change_tax_regime_process(
            core_db_session,
            inn=inn,
            outer_id=outer_id,
            status="ERROR",
            refusal_description="QA failed tax-object-change process",
        )

        try:
            response = admin_client.post(
                f"/api/v1/admin/taxpayers/{inn}/processes/tax-object-change-cancel/restart",
                headers=admin_auth_headers,
            )

            assert response.status_code == 409, f"Expected 409, got {response.status_code}: {response.text}"
            assert (
                "ACTION_NOT_ALLOWED" in response.text
                or "Перезапуск отправки невозможен. Проверьте текущий статус операции" in response.text
            )
            cancel_count = _fetch_one(
                core_db_session,
                "SELECT COUNT(*) AS count FROM cancel_document WHERE inn = :inn",
                {"inn": inn},
            )
            assert cancel_count is not None
            assert cancel_count["count"] == 0
        finally:
            _cleanup_test_data(core_db_session, inn)

    @allure.title("PKAUSN-1664: restart uses latest cancel and returns 409 when it is INIT")
    def test_restart_returns_409_when_latest_cancel_is_init(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
    ) -> None:
        inn = _test_inn("1664")
        outer_id = f"qa-toc-latest-init-{uuid.uuid4()}"
        failed_cancel_id = f"qa-cancel-failed-{uuid.uuid4()}"
        init_cancel_id = f"qa-cancel-init-{uuid.uuid4()}"
        _cleanup_test_data(core_db_session, inn)
        _insert_profile(core_db_session, inn)
        _insert_change_tax_regime_process(
            core_db_session,
            inn=inn,
            outer_id=outer_id,
            status="ERROR",
            refusal_description="QA failed tax-object-change process",
        )
        _insert_cancel_document(
            core_db_session,
            cancel_id=failed_cancel_id,
            inn=inn,
            document_id=outer_id,
            status="FAILED",
            updated_expr="NOW() - INTERVAL '1 day'",
        )
        _insert_cancel_document(
            core_db_session,
            cancel_id=init_cancel_id,
            inn=inn,
            document_id=outer_id,
            status="INIT",
        )

        try:
            response = admin_client.post(
                f"/api/v1/admin/taxpayers/{inn}/processes/tax-object-change-cancel/restart",
                headers=admin_auth_headers,
            )

            assert response.status_code == 409, f"Expected 409, got {response.status_code}: {response.text}"
            assert (
                "ACTION_NOT_ALLOWED" in response.text
                or "Перезапуск отправки невозможен. Проверьте текущий статус операции" in response.text
            )
            cancel_rows = _fetch_all(
                core_db_session,
                "SELECT id, status FROM cancel_document WHERE inn = :inn ORDER BY id",
                {"inn": inn},
            )
            assert cancel_rows == sorted(
                [
                    {"id": failed_cancel_id, "status": "FAILED"},
                    {"id": init_cancel_id, "status": "INIT"},
                ],
                key=lambda row: row["id"],
            )
        finally:
            _cleanup_test_data(core_db_session, inn)


@allure.feature("Admin Panel — Taxpayer Processes")
@allure.story("GET possibility-check security")
@pytest.mark.admin_api
@pytest.mark.pkausn_1815
class TestPossibilityCheckInternalInfo:
    """Regression coverage for PKAUSN-1815."""

    @allure.title("PKAUSN-1815: possibility-check GET does not expose internal FNS endpoint")
    def test_possibility_check_get_masks_internal_refusal_info(
        self,
        admin_client: HttpClient,
        admin_auth_headers: dict[str, str],
        core_db_session: DatabaseSession,
    ) -> None:
        """Источник: Jira PKAUSN-1815, GitLab ausn-core MR !591."""
        inn = _test_inn("1815")
        process_id = f"qa-pc-mask-{uuid.uuid4().hex}"
        _cleanup_test_data(core_db_session, inn)
        _insert_profile(core_db_session, inn)
        _insert_possibility_process(
            core_db_session,
            inn=inn,
            process_id=process_id,
            status="ERROR",
            stage="FAILED",
            refusal_description=FAULTSTRING_DESCRIPTION,
        )

        try:
            response = admin_client.get(
                f"/api/v1/admin/taxpayers/{inn}/processes/possibility-check",
                headers=admin_auth_headers,
            )

            assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
            processes = _extract_possibility_processes(response.json())
            process = next(item for item in processes if item["id"] == process_id)
            refusal_to_accept = process.get("refusalToAccept")

            assert refusal_to_accept, "ERROR process must include client-safe refusalToAccept"
            refusal = refusal_to_accept[0]
            assert refusal["reasonCode"] == "CONNECTION_ERROR"
            assert refusal["reasonDescription"] == FAULTSTRING_TEXT
            exposed_text = str(refusal)
            assert not any(
                re.search(re.escape(marker), exposed_text, re.IGNORECASE) for marker in INTERNAL_INFO_MARKERS
            )
        finally:
            _cleanup_test_data(core_db_session, inn)
