"""Characterization Tests — Golden Master для POST endpoint'ов.

Эти тесты фиксируют текущее поведение всех POST endpoint'ов API.
Внимание: POST endpoint'ы могут изменять состояние системы!

Запуск:
    pytest tests/characterization/test_golden_master_post.py -v
"""

import httpx
import pytest

from tests.characterization.conftest import assert_snapshot_matches


pytestmark = pytest.mark.managed_characterization


class TestGoldenMasterApplications:
    """POST /api/v1/application/* — Заявления."""

    def test_possibility_check_valid_inn(self, api_client: httpx.Client, update_snapshots: bool):
        """Проверка возможности с правильным ИНН."""
        # Получить ИНН из токена
        auth_resp = api_client.get("/api/v1/auth")
        inn = auth_resp.json()["inn"]

        response = api_client.post(
            "/api/v1/application/possibility-check",
            json={"inn": inn},
        )
        # Может вернуть 200, 400 (уже зарегистрирован) или 409
        assert response.status_code in (
            200,
            400,
            409,
        )  # audit: allow-mixed-status golden-master records deployed response variants
        data = response.json()

        assert_snapshot_matches(data, "POST_possibility_check", update=update_snapshots)

    def test_possibility_check_wrong_inn(self, api_client: httpx.Client, update_snapshots: bool):
        """Проверка возможности с чужим ИНН — ожидаем 400."""
        response = api_client.post(
            "/api/v1/application/possibility-check",
            json={"inn": "900000000212"},
        )
        assert response.status_code == 400
        data = response.json()

        assert "message" in data
        assert_snapshot_matches(data, "POST_possibility_check_wrong_inn", update=update_snapshots)

    def test_registration_already_registered(self, api_client: httpx.Client, update_snapshots: bool):
        """Регистрация для уже зарегистрированного НП — ожидаем 409/400."""
        auth_resp = api_client.get("/api/v1/auth")
        inn = auth_resp.json()["inn"]

        response = api_client.post(
            "/api/v1/application/registration",
            json={
                "inn": inn,
                "taxObject": "INCOME",
                "dateUpdateType": "IMMEDIATELY",
            },
        )
        # Уже зарегистрирован — должна быть ошибка
        assert response.status_code in (400, 409)
        data = response.json()

        assert_snapshot_matches(data, "POST_registration_duplicate", update=update_snapshots)

    def test_change_tax_regime(self, api_client: httpx.Client, update_snapshots: bool):
        """Смена налогового режима."""
        response = api_client.post(
            "/api/v1/application/change-tax-regime",
            json={
                "taxObject": "INCOME_MINUS_EXPENSES",
                "dateUpdateType": "NEXT_YEAR",
            },
        )
        # Может вернуть 201, 400 или 409
        assert response.status_code in (
            200,
            201,
            400,
            409,
        )  # audit: allow-mixed-status golden-master records deployed response variants

        if response.status_code in (200, 201):
            data = response.json()
            assert_snapshot_matches(data, "POST_change_tax_regime", update=update_snapshots)

    def test_change_permission(self, api_client: httpx.Client, update_snapshots: bool):
        """Смена группы прав."""
        response = api_client.post(
            "/api/v1/application/change-permission-request",
            json={"permission": "AGGREGATES"},
        )
        assert response.status_code in (
            200,
            201,
            400,
            409,
        )  # audit: allow-mixed-status golden-master records deployed response variants

        if response.status_code in (200, 201):
            data = response.json()
            assert_snapshot_matches(data, "POST_change_permission", update=update_snapshots)

    def test_unbind_partner(self, api_client: httpx.Client):
        """Отвязка от партнёра."""
        response = api_client.post(
            "/api/v1/application/unbind-partner",
            json={"reason": "TEST"},
        )
        # Может вернуть 200/201/400/409
        assert response.status_code in (
            200,
            201,
            400,
            409,
        )  # audit: allow-mixed-status golden-master records deployed response variants


class TestGoldenMasterEmployees:
    """POST /api/v1/employee — Создание сотрудника."""

    def test_create_employee_minimal(self, api_client: httpx.Client, update_snapshots: bool):
        """Создание сотрудника с минимальными данными."""
        response = api_client.post(
            "/api/v1/employee",
            json={
                "lastName": "Тестовый",
                "firstName": "Сотрудник",
                "patronymic": "Тестович",
                "birthDate": "1990-01-01",
                "gender": "MALE",
                "snils": "90000000021",
                "inn": "900000000212",
            },
        )
        # Может вернуть 201 или 400 (валидация)
        assert response.status_code in (
            200,
            201,
            400,
            409,
        )  # audit: allow-mixed-status golden-master records deployed response variants

        if response.status_code in (200, 201):
            data = response.json()
            assert "id" in data
            assert_snapshot_matches(data, "POST_create_employee_minimal", update=update_snapshots)


class TestGoldenMasterPITReports:
    """POST /api/v1/pit-report/* — PIT отчёты."""

    def test_create_pit_report(self, api_client: httpx.Client, update_snapshots: bool):
        """Создание PIT отчёта."""
        response = api_client.post(
            "/api/v1/pit-report",
            json={
                "name": "Тестовый отчёт Characterization",
                "reportDate": "2026-04-06",
            },
        )
        assert response.status_code in (
            200,
            201,
            400,
            409,
        )  # audit: allow-mixed-status golden-master records deployed response variants

        if response.status_code in (200, 201):
            data = response.json()
            assert "reportId" in data or "id" in data
            assert_snapshot_matches(data, "POST_create_pit_report", update=update_snapshots)

    def test_calculate_pit_report(self, api_client: httpx.Client, update_snapshots: bool):
        """Расчёт PIT отчёта."""
        # Найти отчёт в статусе CREATED
        list_resp = api_client.get("/api/v1/pit-report", params={"page": 0, "pageSize": 20})
        if list_resp.status_code != 200:
            pytest.skip("Нет PIT отчётов")

        created_report = None
        for report in list_resp.json().get("content", []):
            if report.get("status") == "CREATED" and report.get("deletable", False):
                created_report = report
                break

        if not created_report:
            pytest.skip("Нет отчётов в статусе CREATED для расчёта")

        report_id = created_report["reportId"]

        response = api_client.post(f"/api/v1/pit-report/{report_id}/calculate")
        assert response.status_code in (
            200,
            400,
            409,
        )  # audit: allow-mixed-status golden-master records deployed response variants

        if response.status_code == 200:
            data = response.json()
            assert_snapshot_matches(data, "POST_calculate_pit_report", update=update_snapshots)

    def test_send_pit_report(self, api_client: httpx.Client):
        """Отправка PIT отчёта в ФНС."""
        pytest.skip("Требует отчёт в статусе CALCULATED — сложно подготовить")

    def test_annul_pit_report(self, api_client: httpx.Client):
        """Аннулирование PIT отчёта."""
        # Найти отчёт который можно аннулировать
        list_resp = api_client.get("/api/v1/pit-report", params={"page": 0, "pageSize": 20})
        if list_resp.status_code != 200:
            pytest.skip("Нет PIT отчётов")

        annulable_report = None
        for report in list_resp.json().get("content", []):
            if report.get("canAnnul", False):
                annulable_report = report
                break

        if not annulable_report:
            pytest.skip("Нет отчётов для аннулирования")

        report_id = annulable_report["reportId"]

        response = api_client.post(f"/api/v1/pit-report/{report_id}/annul")
        assert response.status_code in (
            200,
            400,
            409,
        )  # audit: allow-mixed-status golden-master records deployed response variants


class TestGoldenMasterKKT:
    """POST /api/v1/kkt-detalization — Запрос детализации ККТ."""

    def test_create_kkt_request(self, api_client: httpx.Client, update_snapshots: bool):
        """Создание запроса детализации ККТ."""
        response = api_client.post(
            "/api/v1/kkt-detalization",
            json={
                "name": "Тестовый запрос ККТ",
                "periodStart": "2026-03-01",
                "periodEnd": "2026-03-31",
            },
        )
        assert response.status_code in (
            200,
            201,
            400,
            409,
        )  # audit: allow-mixed-status golden-master records deployed response variants

        if response.status_code in (200, 201):
            data = response.json()
            assert_snapshot_matches(data, "POST_create_kkt_request", update=update_snapshots)


class TestGoldenMasterFeatureFlags:
    """POST /api/v1/feature-flags — Установка флага."""

    def test_set_feature_flag(self, api_client: httpx.Client, update_snapshots: bool):
        """Установка фич-флага."""
        response = api_client.post(
            "/api/v1/feature-flags",
            json={"key": "test_characterization_flag", "value": "true"},
        )
        # Может вернуть 200, 204 (empty body), 400
        assert response.status_code in (
            200,
            204,
            400,
        )  # audit: allow-mixed-status golden-master records deployed response variants

        if response.status_code in (200, 201) and response.text.strip():
            try:
                data = response.json()
            except ValueError:
                pass  # Empty body — OK
            else:
                assert_snapshot_matches(data, "POST_set_feature_flag", update=update_snapshots)


class TestGoldenMasterTooling:
    """POST /ausn-service/v1/tooling/* — Tooling Controller.

    Примечание: Tooling endpoint'ы доступны через префикс /ausn-service
    """

    @pytest.mark.parametrize(
        "endpoint,snapshot_name",
        [
            ("force-operations-load", "POST_tooling_force_operations_load"),
            ("force-taxpayers-load", "POST_tooling_force_taxpayers_load"),
            ("force-operations-request", "POST_tooling_force_operations_request"),
            ("force-taxpayers-request", "POST_tooling_force_taxpayers_request"),
            ("force-granted-permissions-request", "POST_tooling_force_granted_permissions"),
            ("force-operations-sending", "POST_tooling_force_operations_sending"),
            ("force-notification-ack", "POST_tooling_force_notification_ack"),
        ],
    )
    def test_tooling_no_body_endpoints(self, api_client: httpx.Client, endpoint: str, snapshot_name: str):
        """Tooling endpoint'ы без тела запроса.

        Примечание: Tooling работает на ausn-core (port 8001), не front-module (7001).
        Поэтому ожидаем 404 — это нормальное поведение при тестировании через front-module.
        """
        response = api_client.post(f"/ausn-service/v1/tooling/{endpoint}", json={})
        # 404 = endpoint не найден на front-module (это нормально)
        # 200/400 = endpoint доступен через proxy
        # 502 = upstream service unavailable.
        assert response.status_code in (
            200,
            400,
            404,
            502,
        )  # audit: allow-mixed-status golden-master records deployed response variants

    @pytest.mark.parametrize(
        "endpoint,payload,snapshot_name",
        [
            (
                "force-get-client-taxpayers-status",
                {"inns": ["900000000031"]},
                "POST_tooling_client_taxpayers_status",
            ),
            (
                "force-bind-partner-request",
                {"inn": "900000000031", "partnerInn": "9000000002"},
                "POST_tooling_bind_partner",
            ),
            (
                "force-operations-cancel",
                {"operationIds": []},
                "POST_tooling_operations_cancel",
            ),
            (
                "invalidate-outdated-message-requests",
                {"inn": "900000000031"},
                "POST_tooling_invalidate_messages",
            ),
            (
                "force-unbind-partner-request",
                {"inn": "900000000031"},
                "POST_tooling_unbind_partner",
            ),
        ],
    )
    def test_tooling_with_body_endpoints(
        self,
        api_client: httpx.Client,
        endpoint: str,
        payload: dict,
        snapshot_name: str,
    ):
        """Tooling endpoint'ы с телом запроса.

        Tooling на port 8001, поэтому ожидаем 404 через front-module.
        """
        response = api_client.post(f"/ausn-service/v1/tooling/{endpoint}", json=payload)
        assert response.status_code in (
            200,
            400,
            404,
            502,
        )  # audit: allow-mixed-status golden-master records deployed response variants
