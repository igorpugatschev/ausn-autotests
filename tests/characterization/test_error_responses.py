"""Characterization Tests — Negative (ошибки валидации, авторизации, не найдено).

Эти тесты фиксируют текущее поведение API при ошибках:
- 400 Bad Request (валидация)
- 401 Unauthorized (авторизация)
- 403 Forbidden (права)
- 404 Not Found (ресурс не найден)
- 405 Method Not Allowed (неверный метод)
- 409 Conflict (конфликт данных)

Запуск:
    pytest tests/characterization/test_error_responses.py -v
"""

from dataclasses import dataclass

import httpx
import pytest

from tests.characterization.conftest import assert_snapshot_matches


@dataclass(frozen=True)
class UnauthorizedCase:
    endpoint: str
    snapshot_id: str


UNAUTHORIZED_CASES = (
    UnauthorizedCase("/api/v1/auth", "ERROR_401_Auth_без_токена"),
    UnauthorizedCase("/api/v1/taxpayer", "ERROR_401_Taxpayer_без_токена"),
    UnauthorizedCase("/api/v1/operation/recent", "ERROR_401_Operations_без_токена"),
    UnauthorizedCase("/api/v1/employee", "ERROR_401_Employees_без_токена"),
    UnauthorizedCase("/api/v1/notification", "ERROR_401_Notifications_без_токена"),
    UnauthorizedCase("/api/v1/pit-report", "ERROR_401_PIT_Reports_без_токена"),
    UnauthorizedCase("/api/v1/accrual/balance", "ERROR_401_Accruals_без_токена"),
    UnauthorizedCase("/api/v1/help", "ERROR_401_Help_без_токена"),
    UnauthorizedCase("/api/v1/bankinfo", "ERROR_401_Bank_Info_без_токена"),
)


class TestErrorResponses401:
    """401 Unauthorized — отсутствие или неверность токена."""

    @pytest.mark.parametrize(
        "case",
        UNAUTHORIZED_CASES,
        ids=lambda case: case.snapshot_id,
    )
    def test_no_auth_token(self, base_url: str, case: UnauthorizedCase):
        """Запрос без токена — ожидаем 401."""
        with httpx.Client(base_url=base_url, timeout=10.0) as client:
            response = client.get(case.endpoint)

        assert response.status_code == 401, f"Ожидали 401 для {case.endpoint}, получили {response.status_code}"

        data = response.json()
        assert_snapshot_matches(data, case.snapshot_id)


class TestErrorResponses400:
    """400 Bad Request — ошибки валидации."""

    def test_possibility_check_empty_body(self, api_client: httpx.Client):
        """Possibility check с пустым телом."""
        response = api_client.post("/api/v1/application/possibility-check", json={})
        assert response.status_code == 400
        data = response.json()

        assert "message" in data or "code" in data
        assert_snapshot_matches(data, "ERROR_400_possibility_check_empty")

    def test_create_employee_missing_fields(self, api_client: httpx.Client):
        """Создание сотрудника без обязательных полей."""
        response = api_client.post("/api/v1/employee", json={})
        assert response.status_code == 400
        data = response.json()

        assert_snapshot_matches(data, "ERROR_400_create_employee_empty")

    def test_create_kkt_invalid_dates(self, api_client: httpx.Client):
        """Создание запроса ККТ с неверными датами."""
        response = api_client.post(
            "/api/v1/kkt-detalization",
            json={
                "periodStart": "invalid-date",
                "periodEnd": "also-invalid",
            },
        )
        assert response.status_code == 400
        data = response.json()

        assert_snapshot_matches(data, "ERROR_400_kkt_invalid_dates")

    def test_operations_invalid_page_size(self, api_client: httpx.Client):
        """Запрос операций с отрицательным pageSize."""
        response = api_client.get("/api/v1/operation", params={"page": -1, "pageSize": -10})
        assert response.status_code == 400
        data = response.json()
        assert isinstance(data, dict)
        assert isinstance(data.get("message"), str)
        assert isinstance(data.get("detailedMessage"), str)
        for validation_message in ("must be greater than or equal to 0", "must be greater than or equal to 1"):
            assert validation_message in data["message"]
            assert validation_message in data["detailedMessage"]

    def test_update_taxpayer_invalid_email(self, api_client: httpx.Client):
        """Обновление НП с неверным email."""
        response = api_client.put(
            "/api/v1/taxpayer",
            json={"email": "not-an-email"},
        )
        assert response.status_code in (400, 409)

        if response.status_code == 400:
            data = response.json()
            assert_snapshot_matches(data, "ERROR_400_invalid_email")


class TestErrorResponses404:
    """404 Not Found — ресурс не найден."""

    def test_operation_not_found(self, api_client: httpx.Client):
        """Запрос несуществующей операции."""
        response = api_client.get("/api/v1/operation/non-existent-id")
        assert response.status_code in (400, 404)

        if response.status_code == 404:
            data = response.json()
            assert_snapshot_matches(data, "ERROR_404_operation_not_found")

    def test_employee_not_found(self, api_client: httpx.Client):
        """Запрос несуществующего сотрудника."""
        response = api_client.get("/api/v1/employee/00000000-0000-0000-0000-000000000000")
        assert response.status_code in (400, 404)

        if response.status_code == 404:
            data = response.json()
            assert_snapshot_matches(data, "ERROR_404_employee_not_found")

    def test_notification_not_found(self, api_client: httpx.Client):
        """Запрос несуществующего уведомления."""
        response = api_client.get("/api/v1/notification/00000000-0000-0000-0000-000000000000")
        assert response.status_code in (400, 404)

        if response.status_code == 404:
            data = response.json()
            assert_snapshot_matches(data, "ERROR_404_notification_not_found")

    def test_pit_report_not_found(self, api_client: httpx.Client):
        """Запрос несуществующего PIT отчёта."""
        response = api_client.get("/api/v1/pit-report/00000000-0000-0000-0000-000000000000")
        assert response.status_code in (400, 404)

        if response.status_code == 404:
            data = response.json()
            assert_snapshot_matches(data, "ERROR_404_pit_report_not_found")

    def test_application_not_found(self, api_client: httpx.Client):
        """Запрос несуществующего заявления."""
        response = api_client.get("/api/v1/application/00000000-0000-0000-0000-000000000000")
        assert response.status_code in (400, 404)

        if response.status_code == 404:
            data = response.json()
            assert_snapshot_matches(data, "ERROR_404_application_not_found")

    def test_kkt_request_not_found(self, api_client: httpx.Client):
        """Запрос несуществующего запроса ККТ."""
        response = api_client.get("/api/v1/kkt-detalization/non-existent")
        assert response.status_code in (400, 404)


class TestErrorResponses405:
    """405 Method Not Allowed — неверный HTTP метод."""

    @pytest.mark.xfail(
        strict=True,
        reason="confirmed QA service defect: unsupported POST returns 500 instead of 405; Atlassian duplicate check unavailable",
    )
    def test_post_on_get_endpoint(self, api_client: httpx.Client):
        """POST на GET endpoint."""
        response = api_client.post("/api/v1/taxpayer", json={})
        assert response.status_code == 405

    def test_get_on_post_endpoint(self, api_client: httpx.Client):
        """GET на POST endpoint."""
        response = api_client.get("/api/v1/application/possibility-check")
        # Может вернуть 400 (method not allowed), 404 или 405
        assert response.status_code in (400, 404, 405)


class TestErrorResponses409:
    """409 Conflict — конфликт данных."""

    def test_duplicate_employee_snils(self, api_client: httpx.Client):
        """Создание сотрудника с дублирующимся СНИЛС."""
        # Сначала получить существующего сотрудника
        emp_resp = api_client.get("/api/v1/employee", params={"page": 0, "pageSize": 1})
        if emp_resp.status_code != 200 or not emp_resp.json().get("content"):
            pytest.skip("Нет сотрудников")

        existing_snils = emp_resp.json()["content"][0].get("snils")
        if not existing_snils:
            pytest.skip("У сотрудника нет СНИЛС")

        response = api_client.post(
            "/api/v1/employee",
            json={
                "lastName": "Дубликат",
                "firstName": "Тест",
                "patronymic": "Тестович",
                "birthDate": "1990-01-01",
                "gender": "MALE",
                "snils": existing_snils,  # Дублируем!
                "inn": "111111111111",
            },
        )
        # Может вернуть 409 или 400
        assert response.status_code in (400, 409)

        data = response.json()
        assert_snapshot_matches(data, "ERROR_409_duplicate_snils")
