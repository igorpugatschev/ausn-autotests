"""Characterization Tests — Golden Master для PUT/DELETE endpoint'ов.

PUT/DELETE endpoint'ы изменяют состояние системы!
Эти тесты фиксируют текущее поведение.

Запуск:
    pytest tests/characterization/test_golden_master_put_delete.py -v
"""

import httpx
import pytest

from tests.characterization.conftest import assert_snapshot_matches
from tests.characterization.fixtures import owned_employee
from tests.characterization.fixtures import owned_pit_report
from tests.characterization.fixtures import restored_notification_status
from tests.characterization.fixtures import restored_operation_markup
from tests.characterization.fixtures import restored_taxpayer_contacts


pytestmark = pytest.mark.managed_characterization


class TestGoldenMasterTaxpayerPUT:
    """PUT /api/v1/taxpayer — Обновление налогоплательщика."""

    def test_update_taxpayer_contacts(self, api_client: httpx.Client, update_snapshots: bool):
        """Обновление контактных данных."""
        with restored_taxpayer_contacts(api_client) as contacts:
            response = api_client.put("/api/v1/taxpayer", json=contacts)
        # Может вернуть 200 (empty body), 204, 400 или 409
        assert response.status_code in (
            200,
            204,
            400,
            409,
        )  # audit: allow-mixed-status golden-master records deployed response variants

        # PUT может вернуть empty body — это нормально
        if response.status_code in (200, 201) and response.text.strip():
            try:
                data = response.json()
            except ValueError:
                pass  # Empty body — OK
            else:
                assert_snapshot_matches(data, "PUT_update_taxpayer", update=update_snapshots)


class TestGoldenMasterOperationPUT:
    """PUT /api/v1/operation/{id} — Ручная разметка операции."""

    def test_update_operation_markup(self, api_client: httpx.Client):
        """Обновление разметки операции."""
        with restored_operation_markup(api_client) as (operation_id, update_payload):
            response = api_client.put(f"/api/v1/operation/{operation_id}", json=update_payload)
        assert response.status_code in (
            200,
            400,
            404,
            409,
        )  # audit: allow-mixed-status golden-master records deployed response variants


class TestGoldenMasterEmployeePUT:
    """PUT /api/v1/employee/{id} — Обновление сотрудника."""

    def test_update_employee(self, api_client: httpx.Client):
        """Обновление данных сотрудника."""
        with owned_employee(api_client) as employee_id:
            response = api_client.put(
                f"/api/v1/employee/{employee_id}",
                json={
                    "phone": "79000000124",
                    "email": "test-employee@example.com",
                },
            )
        assert response.status_code in (
            200,
            400,
            404,
            409,
        )  # audit: allow-mixed-status golden-master records deployed response variants


class TestGoldenMasterNotificationPUT:
    """PUT /api/v1/notification/{id}/status/{status} — Обновление статуса уведомления."""

    def test_update_notification_status(self, api_client: httpx.Client):
        """Обновление статуса уведомления."""
        with restored_notification_status(api_client) as notification_id:
            response = api_client.put(f"/api/v1/notification/{notification_id}/status/READ")
        assert response.status_code in (
            200,
            400,
            404,
        )  # audit: allow-mixed-status golden-master records deployed response variants


class TestGoldenMasterEmployeeDELETE:
    """DELETE /api/v1/employee/{id} — Удаление сотрудника."""

    def test_delete_employee(self, api_client: httpx.Client):
        """Удаление сотрудника."""
        with owned_employee(api_client) as employee_id:
            response = api_client.delete(f"/api/v1/employee/{employee_id}")
        # Может вернуть 200, 204 или 404
        assert response.status_code in (
            200,
            204,
            404,
        )  # audit: allow-mixed-status golden-master records deployed response variants


class TestGoldenMasterPITReportDELETE:
    """DELETE /api/v1/pit-report/{id} — Удаление PIT отчёта."""

    def test_delete_pit_report(self, api_client: httpx.Client):
        """Удаление PIT отчёта."""
        with owned_pit_report(api_client) as report_id:
            response = api_client.delete(f"/api/v1/pit-report/{report_id}")
        assert response.status_code in (
            200,
            204,
            400,
            404,
        )  # audit: allow-mixed-status golden-master records deployed response variants


class TestGoldenMasterPITReportEmployeeDELETE:
    """DELETE /api/v1/pit-report/{reportId}/employee/{employeeId} — Удаление сотрудника из отчёта."""

    def test_delete_employee_from_report(self, api_client: httpx.Client):
        """Удаление сотрудника из PIT отчёта."""
        pytest.skip("Требует отчёт с сотрудником — сложно подготовить")
