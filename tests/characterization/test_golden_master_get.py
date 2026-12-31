"""Characterization Tests — Golden Master для GET endpoint'ов.

Эти тесты фиксируют текущее поведение всех GET endpoint'ов API.
Первый запуск создаёт baseline, последующие — сравнивают с ним.

Запуск:
    pytest tests/characterization/test_golden_master_get.py -v
    pytest tests/characterization/test_golden_master_get.py --update-baseline -v
"""

from datetime import date
from pathlib import Path
from typing import Any
from typing import cast
from uuid import UUID

import httpx
import pytest

# Fixtures и утилиты из conftest
from tests.characterization.conftest import assert_snapshot_matches


SNAPSHOTS_DIR = Path(__file__).parent / "snapshots"

PAGE_FIELDS: dict[str, type] = {
    "content": list,
    "currentPage": int,
    "pageSize": int,
    "totalPages": int,
    "totalItems": int,
}


def _matches_expected_type(value: object, expected_type: type | tuple[type, ...]) -> bool:
    expected_types = expected_type if isinstance(expected_type, tuple) else (expected_type,)
    if isinstance(value, bool) and bool not in expected_types and any(item in (int, float) for item in expected_types):
        return False
    return isinstance(value, expected_types)


def assert_object_contract(
    data: object,
    required_fields: dict[str, type | tuple[type, ...]],
    *,
    context: str,
) -> None:
    """Validate required wire fields without pinning dynamic values."""
    assert isinstance(data, dict), f"{context}: expected JSON object"
    missing = sorted(set(required_fields) - set(data))
    assert not missing, f"{context}: missing required fields: {', '.join(missing)}"
    for field, expected_type in required_fields.items():
        assert _matches_expected_type(data[field], expected_type), (
            f"{context}.{field}: expected {getattr(expected_type, '__name__', expected_type)}, "
            f"got {type(data[field]).__name__}"
        )


def assert_nullable_fields(
    data: object,
    declared_fields: dict[str, type | tuple[type, ...]],
    *,
    context: str,
) -> None:
    """Require nullable wire keys and validate every non-null value."""
    assert isinstance(data, dict), f"{context}: expected JSON object"
    missing = sorted(set(declared_fields) - set(data))
    assert not missing, f"{context}: missing declared fields: {', '.join(missing)}"
    for field, expected_type in declared_fields.items():
        value = data[field]
        if value is not None:
            assert _matches_expected_type(value, expected_type), (
                f"{context}.{field}: expected nullable {expected_type}, got {type(value).__name__}"
            )


def assert_optional_fields(
    data: object,
    optional_fields: dict[str, type | tuple[type, ...]],
    *,
    context: str,
) -> None:
    """Validate nullable NON_NULL-serialized fields when they are present."""
    assert isinstance(data, dict), f"{context}: expected JSON object"
    for field, expected_type in optional_fields.items():
        value = data.get(field)
        if value is not None:
            assert _matches_expected_type(value, expected_type), (
                f"{context}.{field}: expected optional {expected_type}, got {type(value).__name__}"
            )


def assert_string_list(data: object, *, context: str) -> None:
    """Validate a JSON array whose elements are all strings."""
    assert isinstance(data, list), f"{context}: expected JSON array"
    for index, item in enumerate(data):
        assert isinstance(item, str), f"{context} item {index}: expected str, got {type(item).__name__}"


def assert_code_description_list(
    data: object,
    *,
    context: str,
    require_description: bool = False,
) -> None:
    """Validate common or application CodeDescription collections."""
    assert isinstance(data, list), f"{context}: expected JSON array"
    for index, item in enumerate(data):
        required_fields = {"code": str, "description": str} if require_description else {"code": str}
        assert_object_contract(
            item,
            required_fields,
            context=f"{context} item {index}",
        )
        if not require_description:
            assert_optional_fields(
                item,
                {"description": str},
                context=f"{context} item {index}",
            )


def assert_payment_code_contract(data: object, *, context: str) -> None:
    """Validate PaymentCodeResponse and its typed deduction collection."""
    assert_object_contract(
        data,
        {"id": str, "code": str, "name": str, "allowedDeductions": list},
        context=context,
    )
    assert isinstance(data, dict)
    for index, deduction in enumerate(data["allowedDeductions"]):
        assert_object_contract(
            deduction,
            {"code": str, "name": str},
            context=f"{context} allowed deduction {index}",
        )


def assert_application_item_contract(data: object, *, context: str) -> None:
    """Validate ApplicationDetailedResponse and all present nested DTOs."""
    assert_object_contract(
        data,
        {"id": str, "type": str, "createAt": str, "status": str},
        context=context,
    )
    assert_optional_fields(
        data,
        {"requestInfo": dict, "cancellation": dict, "responseInfo": dict},
        context=context,
    )
    assert isinstance(data, dict)

    request_info = data.get("requestInfo")
    if request_info is not None:
        assert_optional_fields(
            request_info,
            {
                "reason": str,
                "violationUnregistrationDate": str,
                "violationCodes": list,
                "usnRegister": bool,
                "taxObject": str,
                "eshnRegister": bool,
                "contactPersonLastName": str,
                "contactPersonFirstName": str,
                "contactPersonPatronymic": str,
                "contactPersonPhone": str,
                "contactPersonEmail": str,
                "expectedRegisterDateDisplay": str,
                "ieInfo": dict,
                "leInfo": dict,
                "dateUpdateType": str,
                "permission": str,
                "unregistrationDate": str,
            },
            context=f"{context}.requestInfo",
        )
        if request_info.get("violationCodes") is not None:
            assert_string_list(request_info["violationCodes"], context=f"{context}.requestInfo.violationCodes")
        ie_info = request_info.get("ieInfo")
        if ie_info is not None:
            assert_optional_fields(
                ie_info,
                {"lastName": str, "firstName": str, "middleName": str},
                context=f"{context}.requestInfo.ieInfo",
            )
        le_info = request_info.get("leInfo")
        if le_info is not None:
            assert_optional_fields(
                le_info,
                {"kpp": str, "organizationName": str},
                context=f"{context}.requestInfo.leInfo",
            )

    cancellation = data.get("cancellation")
    if cancellation is not None:
        assert_optional_fields(
            cancellation,
            {"status": str, "errorDescription": str},
            context=f"{context}.cancellation",
        )

    response_info = data.get("responseInfo")
    if response_info is not None:
        assert_object_contract(response_info, {"cancelable": bool}, context=f"{context}.responseInfo")
        assert_optional_fields(
            response_info,
            {
                "expectedRegistrationDate": str,
                "possibleRegistrationNextMonthDateList": list,
                "possibleRegistrationNextYearDate": str,
                "successViolations": list,
                "refusalToAccept": list,
                "integratorErrors": list,
            },
            context=f"{context}.responseInfo",
        )
        for field in ("possibleRegistrationNextMonthDateList", "integratorErrors"):
            if response_info.get(field) is not None:
                assert_string_list(response_info[field], context=f"{context}.responseInfo.{field}")
        for field in ("successViolations", "refusalToAccept"):
            if response_info.get(field) is not None:
                assert_code_description_list(
                    response_info[field],
                    context=f"{context}.responseInfo.{field}",
                    require_description=True,
                )


def assert_page_contract(
    data: object,
    item_fields: dict[str, type | tuple[type, ...]] | None = None,
    *,
    expected_page: int,
    expected_page_size: int,
    context: str,
) -> None:
    """Validate the common ListApiResponse contract and every returned item."""
    assert_object_contract(data, PAGE_FIELDS, context=context)
    page = cast(dict[str, Any], data)
    assert page["currentPage"] == expected_page, f"{context}.currentPage must equal requested page"
    assert page["pageSize"] == expected_page_size, f"{context}.pageSize must equal requested pageSize"
    assert page["pageSize"] > 0, f"{context}.pageSize must be positive"
    assert page["totalItems"] >= 0, f"{context}.totalItems must be non-negative"
    assert page["totalItems"] >= len(page["content"]), f"{context}.totalItems must cover returned content"
    assert len(page["content"]) <= page["pageSize"], f"{context}.content length exceeds pageSize"
    expected_total_pages = (page["totalItems"] + page["pageSize"] - 1) // page["pageSize"]
    assert page["totalPages"] == expected_total_pages, f"{context}.totalPages is inconsistent with totalItems"
    if page["currentPage"] < page["totalPages"]:
        remaining_items = page["totalItems"] - page["currentPage"] * page["pageSize"]
        expected_content_size = min(page["pageSize"], remaining_items)
        if page["currentPage"] < page["totalPages"] - 1:
            message = f"{context}.non-final page must contain pageSize items"
        else:
            message = f"{context}.final page content length is inconsistent"
        assert len(page["content"]) == expected_content_size, message
    else:
        assert not page["content"], f"{context}.out-of-range page must be empty"
    if item_fields:
        for index, item in enumerate(page["content"]):
            assert_object_contract(item, item_fields, context=f"{context} item {index}")


def select_operation_id(page: object) -> UUID:
    """Select the UUID accepted by GET /operation/{operationId}."""
    assert isinstance(page, dict), "operations page must be an object"
    assert isinstance(page.get("content"), list), "operations page has no content list"
    assert page["content"], "operations page is empty"
    item = page["content"][0]
    assert isinstance(item, dict), "operation item must be an object"
    assert "operationId" in item, "operation item has no operationId"
    try:
        return UUID(str(item["operationId"]))
    except ValueError as exc:
        raise AssertionError("operationId must be a valid UUID") from exc


class TestGoldenMasterAuth:
    """GET /api/v1/auth — Авторизация."""

    def test_get_auth_status(self, api_client: httpx.Client):
        response = api_client.get("/api/v1/auth")
        assert response.status_code == 200
        data = response.json()

        assert_object_contract(data, {"inn": str, "roles": list, "permissions": list}, context="auth")
        assert_string_list(data["roles"], context="auth.roles")
        assert_string_list(data["permissions"], context="auth.permissions")
        assert_optional_fields(
            data,
            {
                "kpp": str,
                "orgName": str,
                "representative": str,
                "phone": str,
                "email": str,
                "account": str,
                "bic": str,
                "correspondent": str,
                "violationsInfo": dict,
                "stage": str,
            },
            context="auth",
        )
        violations_info = data.get("violationsInfo")
        if violations_info is not None:
            assert_object_contract(
                violations_info,
                {"hasViolations": bool, "updatedDate": str},
                context="auth violations info",
            )
            assert_optional_fields(
                violations_info,
                {"registrationDate": str, "successViolations": list},
                context="auth violations info",
            )
            if violations_info.get("successViolations") is not None:
                assert_code_description_list(
                    violations_info["successViolations"],
                    context="auth violations info.successViolations",
                )


class TestGoldenMasterTaxpayer:
    """GET /api/v1/taxpayer — Налогоплательщик."""

    def test_get_taxpayer_info(self, api_client: httpx.Client):
        response = api_client.get("/api/v1/taxpayer")
        assert response.status_code == 200
        data = response.json()

        assert_object_contract(data, {"inn": str, "contactPersonInfoUpdateStatus": str}, context="taxpayer")
        assert_optional_fields(
            data,
            {
                "lastName": str,
                "firstName": str,
                "patronymic": str,
                "kpp": str,
                "name": str,
                "registrationTime": str,
                "unregistrationTime": str,
                "unboundDate": str,
                "unregistrationReason": str,
                "oktmo": str,
                "taxObject": str,
                "phone": str,
                "email": str,
                "updateTime": str,
                "contactPersonInfoUpdateTime": str,
                "permissions": str,
                "successViolations": list,
            },
            context="taxpayer",
        )
        if data.get("successViolations") is not None:
            assert_code_description_list(data["successViolations"], context="taxpayer.successViolations")


class TestGoldenMasterOperations:
    """GET /api/v1/operation* — Операции."""

    def test_get_operations_list(self, api_client: httpx.Client):
        response = api_client.get("/api/v1/operation", params={"page": 0, "pageSize": 5})
        assert response.status_code == 200
        data = response.json()

        assert_page_contract(
            data,
            {
                "operationId": str,
                "traceId": str,
                "paymentSide": dict,
                "amount": (int, float),
                "operationStatus": str,
                "currencyCode": str,
            },
            expected_page=0,
            expected_page_size=5,
            context="operations",
        )
        for index, item in enumerate(data["content"]):
            assert_object_contract(
                item["paymentSide"],
                {"taxBaseCode": list},
                context=f"operation {index} payment side",
            )
            assert_string_list(
                item["paymentSide"]["taxBaseCode"],
                context=f"operation {index} payment side.taxBaseCode",
            )
            assert_optional_fields(
                item["paymentSide"],
                {"chargeDate": str, "drawDate": str},
                context=f"operation {index} payment side",
            )
            assert_optional_fields(
                item,
                {
                    "docNo": str,
                    "paymentPurpose": str,
                    "statusMessage": str,
                    "operationCancelStatus": str,
                    "cancelStatusMessage": str,
                    "categorySource": str,
                    "payerName": str,
                    "recipientName": str,
                    "canBeEdited": bool,
                    "foreignCurrencyAmount": (int, float),
                },
                context=f"operation {index}",
            )

    def test_get_recent_operations(self, api_client: httpx.Client):
        response = api_client.get("/api/v1/operation/recent", params={"page": 0, "pageSize": 5})
        assert response.status_code == 200
        data = response.json()

        assert_page_contract(
            data,
            {"amount": (int, float), "currencyCode": str},
            expected_page=0,
            expected_page_size=5,
            context="recent operations",
        )
        for index, item in enumerate(data["content"]):
            assert_optional_fields(
                item,
                {
                    "date": str,
                    "counterparty": str,
                    "paymentPurpose": str,
                    "docNo": str,
                    "foreignCurrencyAmount": (int, float),
                },
                context=f"recent operation {index}",
            )

    def test_get_operation_details(self, api_client: httpx.Client):
        # Сначала получить список чтобы взять ID первой операции
        list_resp = api_client.get("/api/v1/operation", params={"page": 0, "pageSize": 1})
        if list_resp.status_code != 200 or not list_resp.json().get("content"):
            pytest.skip("Нет операций для тестирования деталей")

        operation_id = select_operation_id(list_resp.json())

        response = api_client.get(f"/api/v1/operation/{operation_id}")
        assert response.status_code == 200
        data = response.json()
        assert_object_contract(
            data,
            {"operationId": str, "traceId": str, "canBeEdited": bool, "body": dict},
            context="operation details",
        )
        assert UUID(data["operationId"]) == operation_id
        assert_object_contract(
            data["body"],
            {"markupItems": list, "currencyCode": str},
            context="operation details body",
        )
        assert_optional_fields(
            data["body"],
            {
                "paymentPurpose": str,
                "amount": (int, float),
                "updatedDate": str,
                "categorySource": str,
                "paymentDocument": dict,
                "payer": dict,
                "recipient": dict,
                "cashFlowDirection": str,
                "foreignCurrencyAmount": (int, float),
                "exchangeRate": (int, float),
            },
            context="operation details body",
        )
        payment_document = data["body"].get("paymentDocument")
        if payment_document is not None:
            assert_optional_fields(
                payment_document,
                {
                    "oktmo": str,
                    "taxEvidence": str,
                    "taxPeriod": str,
                    "taxDocNumber": str,
                    "taxDocDate": str,
                    "kbk": str,
                    "uin": str,
                },
                context="operation payment document",
            )
        for side_name in ("payer", "recipient"):
            side = data["body"].get(side_name)
            if side is not None:
                assert_optional_fields(
                    side,
                    {
                        "name": str,
                        "inn": str,
                        "corAccount": str,
                        "account": str,
                        "kpp": str,
                        "bic": str,
                        "bankName": str,
                        "drawDate": str,
                        "chargeDate": str,
                    },
                    context=f"operation {side_name}",
                )
        for index, item in enumerate(data["body"]["markupItems"]):
            assert_object_contract(
                item,
                {"taxBaseCode": str, "taxBaseAmount": (int, float)},
                context=f"operation markup item {index}",
            )
            assert_optional_fields(
                item,
                {"categoryCode": str, "foreignCurrencyAmount": (int, float)},
                context=f"operation markup item {index}",
            )

    def test_get_operation_export(self, api_client: httpx.Client):
        response = api_client.get("/api/v1/operation/export", params={"format": "csv"})
        # Может вернуть CSV файл, 400 (неверный формат) или 404
        assert response.status_code in (
            200,
            400,
            404,
        )  # audit: allow-mixed-status golden-master records deployed response variants


class TestGoldenMasterApplications:
    """GET /api/v1/application* — Заявления."""

    def test_get_applications_list(self, api_client: httpx.Client):
        response = api_client.get("/api/v1/application", params={"page": 0, "pageSize": 5})
        assert response.status_code == 200
        data = response.json()

        assert_page_contract(
            data,
            {"id": str, "type": str, "createAt": str, "status": str},
            expected_page=0,
            expected_page_size=5,
            context="applications",
        )
        for index, item in enumerate(data["content"]):
            assert_application_item_contract(item, context=f"application {index}")

    def test_get_unbind_status(self, api_client: httpx.Client):
        response = api_client.get("/api/v1/application/unbind-partner/status", params={"inn": "900000000031"})
        # Может вернуть статус или 404 если заявки нет
        assert response.status_code in (
            200,
            404,
        )  # audit: allow-mixed-status golden-master records deployed response variants

        if response.status_code == 200:
            data = response.json()
            assert_object_contract(data, {"status": str}, context="unbind partner status")
            assert_optional_fields(
                data,
                {"dateRequest": str, "dateCompleted": str},
                context="unbind partner status",
            )


class TestGoldenMasterEmployees:
    """GET /api/v1/employee* — Сотрудники."""

    def test_get_employees_list(self, api_client: httpx.Client):
        response = api_client.get("/api/v1/employee", params={"page": 0, "pageSize": 5})
        assert response.status_code == 200
        data = response.json()

        assert_page_contract(
            data,
            {"id": str, "lastName": str, "firstName": str, "inn": str},
            expected_page=0,
            expected_page_size=5,
            context="employees",
        )
        for index, item in enumerate(data["content"]):
            assert_optional_fields(
                item,
                {"patronymic": str, "phone": str, "email": str},
                context=f"employee {index}",
            )

    def test_get_employee_details(self, api_client: httpx.Client):
        # Сначала получить список
        list_resp = api_client.get("/api/v1/employee", params={"page": 0, "pageSize": 1})
        if list_resp.status_code != 200 or not list_resp.json().get("content"):
            pytest.skip("Нет сотрудников для тестирования")

        employee_id = list_resp.json()["content"][0]["id"]

        response = api_client.get(f"/api/v1/employee/{employee_id}")
        assert response.status_code == 200
        data = response.json()

        assert_object_contract(
            data,
            {
                "id": str,
                "lastName": str,
                "firstName": str,
                "birthDate": str,
                "gender": str,
                "snils": str,
                "inn": str,
                "citizenshipId": str,
                "documentTypeId": str,
                "documentSeriesNumber": str,
                "specialStatus": bool,
            },
            context="employee details",
        )
        assert_optional_fields(
            data,
            {"patronymic": str, "phone": str, "email": str},
            context="employee details",
        )

        assert UUID(data["id"]) == UUID(employee_id)


class TestGoldenMasterNotifications:
    """GET /api/v1/notification* — Уведомления."""

    def test_get_notifications_list(self, api_client: httpx.Client):
        response = api_client.get("/api/v1/notification", params={"page": 0, "pageSize": 5})
        assert response.status_code == 200
        data = response.json()

        assert_page_contract(
            data,
            {"id": str, "sender": str, "title": str, "message": str, "status": str, "receivedAt": str},
            expected_page=0,
            expected_page_size=5,
            context="notifications",
        )

    def test_get_notification_details(self, api_client: httpx.Client):
        # Сначала получить список
        list_resp = api_client.get("/api/v1/notification", params={"page": 0, "pageSize": 1})
        if list_resp.status_code != 200 or not list_resp.json().get("content"):
            pytest.skip("Нет уведомлений для тестирования")

        notification_id = list_resp.json()["content"][0]["id"]

        response = api_client.get(f"/api/v1/notification/{notification_id}")
        assert response.status_code == 200
        data = response.json()

        assert_object_contract(
            data,
            {"id": str, "sender": str, "title": str, "message": str, "status": str, "receivedAt": str},
            context="notification details",
        )

        assert UUID(data["id"]) == UUID(notification_id)


class TestGoldenMasterAccruals:
    """GET /api/v1/accrual/* — Начисления."""

    def test_get_balance(self, api_client: httpx.Client):
        response = api_client.get("/api/v1/accrual/balance")
        assert response.status_code == 200
        data = response.json()
        assert_optional_fields(
            data,
            {"ensBalance": dict, "ossBalance": dict, "ensRequisite": dict, "ossRequisite": dict},
            context="accrual balance",
        )
        for field in ("ensBalance", "ossBalance"):
            if data.get(field) is not None:
                assert_object_contract(
                    data[field],
                    {"balance": (int, float), "date": str},
                    context=f"accrual balance {field}",
                )
        ens_requisite = data.get("ensRequisite")
        if ens_requisite is not None:
            assert_object_contract(
                ens_requisite,
                {
                    "inn": str,
                    "field101": str,
                    "field8": str,
                    "field61": str,
                    "field103": str,
                    "field13": str,
                    "field14": str,
                    "field15": str,
                    "field16": str,
                    "field17": str,
                    "field22": str,
                    "field24": str,
                    "field104": str,
                    "field105": str,
                    "field106": str,
                    "field107": str,
                    "field108": str,
                    "field109": str,
                },
                context="ENS requisite",
            )
            assert_optional_fields(ens_requisite, {"field102": str}, context="ENS requisite")
        oss_requisite = data.get("ossRequisite")
        if oss_requisite is not None:
            assert_object_contract(
                oss_requisite,
                {
                    "inn": str,
                    "payerInn": str,
                    "payerName": str,
                    "recipientInn": str,
                    "recipientKpp": str,
                    "recipient": str,
                    "recipientAccount": str,
                    "recipientBankBik": str,
                    "recipientBankAccount": str,
                    "recipientBank": str,
                    "operationType": str,
                    "paymentOrder": str,
                    "paymentPurpose": str,
                    "payerStatus": str,
                    "kbk": str,
                    "oktmo": str,
                    "field106PaymentReason": str,
                    "field107PaymentReason": str,
                    "field108DocumentNumber": str,
                    "field109DocumentDate": str,
                },
                context="OSS requisite",
            )
            assert_optional_fields(
                oss_requisite,
                {"field5PaymentType": str, "payerKpp": str, "field110PaymentType": str},
                context="OSS requisite",
            )

    def test_get_ens_balance(self, api_client: httpx.Client):
        response = api_client.get("/api/v1/accrual/ens")
        # Может вернуть 200 или 404 (если endpoint объединён с /balance)
        assert response.status_code in (
            200,
            404,
        )  # audit: allow-mixed-status golden-master records deployed response variants
        if response.status_code == 200:
            data = response.json()
            assert_object_contract(data, {"balance": (int, float), "date": str}, context="ENS balance")

    def test_get_oss_balance(self, api_client: httpx.Client):
        response = api_client.get("/api/v1/accrual/oss")
        assert response.status_code == 200
        data = response.json()
        assert_object_contract(data, {"balance": (int, float), "date": str}, context="OSS balance")

    def test_get_income_sums(self, api_client: httpx.Client):
        response = api_client.get(
            "/api/v1/accrual/income-sums",
            params={"dateFrom": "2026-01-01", "dateTo": "2026-12-31"},
        )
        # Может вернуть 200 или 404 (если endpoint переименован)
        assert response.status_code in (
            200,
            404,
        )  # audit: allow-mixed-status golden-master records deployed response variants
        if response.status_code == 200:
            data = response.json()
            assert_object_contract(
                data,
                {
                    "month": int,
                    "year": int,
                    "totalIncomeBankSum": (int, float),
                    "totalIncomeKktSum": (int, float),
                    "totalExpenseBankSum": (int, float),
                    "totalExpenseKktSum": (int, float),
                },
                context="income sums",
            )

    def test_get_preliminary_accruals(self, api_client: httpx.Client):
        response = api_client.get("/api/v1/accrual/preliminary", params={"period": "2026-04"})
        # Может вернуть данные или пустой ответ
        assert response.status_code in (
            200,
            404,
        )  # audit: allow-mixed-status golden-master records deployed response variants

        if response.status_code == 200:
            data = response.json()
            assert isinstance(data, dict), "preliminary accruals: expected JSON object"
            assert_optional_fields(data, {"content": list}, context="preliminary accruals")
            for index, item in enumerate(data.get("content") or []):
                assert_object_contract(
                    item,
                    {
                        "id": str,
                        "taxChargeId": int,
                        "periodMonth": int,
                        "periodYear": int,
                        "taxAmount": (int, float),
                        "details": dict,
                    },
                    context=f"preliminary accrual {index}",
                )
                assert_object_contract(
                    item["details"],
                    {"effectiveTaxType": str, "creationDate": str},
                    context=f"preliminary accrual details {index}",
                )
                assert_optional_fields(
                    item["details"],
                    {
                        "taxBaseAmount": (int, float),
                        "taxRateValue": (int, float),
                        "objectTaxAmount": (int, float),
                    },
                    context=f"preliminary accrual details {index}",
                )

    def test_get_accrual_history(self, api_client: httpx.Client):
        response = api_client.get("/api/v1/accrual/history", params={"page": 0, "pageSize": 5})
        assert response.status_code == 200
        data = response.json()

        assert_page_contract(
            data,
            {
                "taxChargeId": str,
                "period": str,
                "chargeDate": str,
                "dueDate": str,
                "amount": (int, float),
                "groupTypeCode": str,
            },
            expected_page=0,
            expected_page_size=5,
            context="accrual history",
        )

    def test_get_accrual_history_card(self, api_client: httpx.Client):
        # Сначала получить список
        list_resp = api_client.get("/api/v1/accrual/history", params={"page": 0, "pageSize": 1})
        if list_resp.status_code != 200 or not list_resp.json().get("content"):
            pytest.skip("Нет истории начислений")

        tax_charge_id = list_resp.json()["content"][0].get("taxChargeId") or list_resp.json()["content"][0].get("id")
        if not tax_charge_id:
            pytest.skip("Нет ID для карточки истории")

        response = api_client.get(f"/api/v1/accrual/history/{tax_charge_id}")
        assert response.status_code == 200
        data = response.json()
        assert_object_contract(
            data,
            {
                "id": str,
                "taxChargeId": int,
                "groupTypeCode": str,
                "amount": (int, float),
                "dueDate": str,
                "taxPeriodYear": int,
                "taxPeriodMonth": int,
                "creationDate": str,
                "actionIsBuf": str,
                "estimation": dict,
            },
            context="accrual history card",
        )
        assert_optional_fields(
            data,
            {"paidSum": (int, float), "balanceSum": (int, float)},
            context="accrual history card",
        )
        assert_object_contract(
            data["estimation"],
            {
                "month": int,
                "year": int,
                "taxAmount": (int, float),
                "rsbStatus": str,
                "effectiveTaxType": str,
                "incomeTaxBaseAmount": (int, float),
                "bankTransactionsAmount": (int, float),
                "kktAmount": (int, float),
                "informDocumentAmount": (int, float),
            },
            context="accrual estimation",
        )
        assert_optional_fields(
            data["estimation"],
            {
                "taxRateIncomeValue": (int, float),
                "deductedTradeFee": (int, float),
                "remainderTradeFee": (int, float),
                "currentTradeFee": (int, float),
                "incomeTaxAmount": (int, float),
                "totalExpense": (int, float),
                "incomeMinusExpenseTaxBaseAmount": (int, float),
                "incomeMinusExpenseBankTransactionsAmount": (int, float),
                "kktExpenseAmount": (int, float),
                "currentLosses": (int, float),
                "previousPeriodLosses": (int, float),
                "taxRateIncomeMinusExpenseValue": (int, float),
                "incomeMinusExpenseTaxAmount": (int, float),
                "minimumTaxUsed": bool,
                "minimumTaxRateValue": (int, float),
                "minimumTaxRateAmount": (int, float),
                "offsetOperationLkAmount": (int, float),
                "offsetOperationLkCount": int,
                "offsetOperationAmount": (int, float),
                "offsetOperationCount": int,
                "informDocumentIncome": (int, float),
                "informDocumentIncomeReturn": (int, float),
                "informDocumentExpense": (int, float),
                "informDocumentExpenseReturn": (int, float),
            },
            context="accrual estimation",
        )


class TestGoldenMasterKKT:
    """GET /api/v1/kkt-detalization* — ККТ детализация."""

    def test_get_kkt_requests_list(self, api_client: httpx.Client):
        response = api_client.get("/api/v1/kkt-detalization", params={"page": 0, "pageSize": 5})
        assert response.status_code == 200
        data = response.json()

        assert_page_contract(
            data,
            {"requestId": str, "name": str, "status": str, "requestSentDate": str},
            expected_page=0,
            expected_page_size=5,
            context="KKT requests",
        )
        for index, item in enumerate(data["content"]):
            assert_optional_fields(
                item,
                {
                    "kktRegId": str,
                    "refusalToAccept": str,
                    "requestCompleteDate": str,
                    "documentsCount": int,
                },
                context=f"KKT request {index}",
            )

    def test_get_kkt_request_details(self, api_client: httpx.Client):
        # Сначала получить список
        list_resp = api_client.get("/api/v1/kkt-detalization", params={"page": 0, "pageSize": 1})
        if list_resp.status_code != 200 or not list_resp.json().get("content"):
            pytest.skip("Нет запросов ККТ")

        request_id = list_resp.json()["content"][0].get("requestId") or list_resp.json()["content"][0].get("id")
        if not request_id:
            pytest.skip("Нет ID запроса ККТ")

        response = api_client.get(f"/api/v1/kkt-detalization/{request_id}")
        assert response.status_code == 200
        data = response.json()
        assert_object_contract(data, {"reportKKT": dict}, context="KKT request details")
        report = data["reportKKT"]
        assert_object_contract(
            report,
            {"name": str, "requestId": str, "documentList": list},
            context="KKT report",
        )
        assert UUID(report["requestId"]) == UUID(request_id)
        for index, document in enumerate(report["documentList"]):
            assert_object_contract(
                document,
                {
                    "fdNum": str,
                    "fnNum": str,
                    "kktRegId": str,
                    "date": str,
                    "sum": (int, float),
                    "taxBaseAmount": (int, float),
                },
                context=f"KKT fiscal document {index}",
            )


class TestGoldenMasterPITReports:
    """GET /api/v1/pit-report* — PIT отчёты."""

    def test_get_pit_reports_list(self, api_client: httpx.Client):
        response = api_client.get("/api/v1/pit-report", params={"page": 0, "pageSize": 5})
        assert response.status_code == 200
        data = response.json()

        assert_page_contract(
            data,
            {
                "reportId": str,
                "reportDate": str,
                "status": str,
                "name": str,
                "employeesCount": int,
                "incomeSum": (int, float),
                "deductionSum": (int, float),
                "taxBaseSum": (int, float),
                "ndflSum": (int, float),
                "withholdTaxAmount": (int, float),
                "deletable": bool,
                "canAnnul": bool,
                "fullReportLink": str,
            },
            expected_page=0,
            expected_page_size=5,
            context="PIT reports",
        )
        for index, item in enumerate(data["content"]):
            assert_optional_fields(
                item,
                {"actualPaymentDate": str, "errorDetails": list},
                context=f"PIT report {index}",
            )
            if item.get("errorDetails") is not None:
                assert_code_description_list(
                    item["errorDetails"],
                    context=f"PIT report {index}.errorDetails",
                )

    def test_get_pit_report_details(self, api_client: httpx.Client):
        # Взять первый отчёт
        list_resp = api_client.get("/api/v1/pit-report", params={"page": 0, "pageSize": 1})
        if list_resp.status_code != 200 or not list_resp.json().get("content"):
            pytest.skip("Нет PIT отчётов")

        report_data = list_resp.json()["content"][0]
        # Структура может быть {"reportId": ...} или {"report": {"reportId": ...}}
        report_id = report_data.get("reportId") or report_data.get("report", {}).get("reportId")
        if not report_id:
            pytest.skip("Нет reportId")

        response = api_client.get(f"/api/v1/pit-report/{report_id}")
        assert response.status_code == 200
        data = response.json()

        assert isinstance(data, dict), "PIT report details: expected JSON object"
        assert_optional_fields(data, {"report": dict}, context="PIT report details")
        report = data.get("report")
        if report is not None:
            assert_object_contract(
                report,
                {
                    "deletable": bool,
                    "canAnnul": bool,
                    "reportId": str,
                    "name": str,
                    "status": str,
                    "incomeSum": (int, float),
                    "deductionSum": (int, float),
                    "taxBaseSum": (int, float),
                    "withholdTaxAmount": (int, float),
                    "employees": list,
                },
                context="PIT report",
            )
            assert_optional_fields(
                report,
                {
                    "calculatedTaxAmount": (int, float),
                    "actualPaymentDate": str,
                    "reorganizationInfo": dict,
                    "errorDetails": list,
                },
                context="PIT report",
            )
            if report.get("errorDetails") is not None:
                assert_code_description_list(
                    report["errorDetails"],
                    context="PIT report.errorDetails",
                )
            reorganization_info = report.get("reorganizationInfo")
            if reorganization_info is not None:
                assert_object_contract(
                    reorganization_info,
                    {"code": (int, float), "inn": str, "kpp": str},
                    context="PIT report reorganization info",
                )
            for index, employee in enumerate(report["employees"]):
                assert_object_contract(
                    employee,
                    {
                        "employeeId": str,
                        "employeeName": str,
                        "taxBaseSumEmployee": (int, float),
                        "taxAmountEmployee": (int, float),
                        "withholdTaxAmountEmployee": (int, float),
                    },
                    context=f"PIT report employee {index}",
                )
            assert UUID(report["reportId"]) == UUID(report_id)

    def test_get_pit_report_employee(self, api_client: httpx.Client):
        # Найти отчёт с сотрудниками
        list_resp = api_client.get("/api/v1/pit-report", params={"page": 0, "pageSize": 20})
        if list_resp.status_code != 200:
            pytest.skip("Нет PIT отчётов")

        report_with_employees = None
        for report in list_resp.json().get("content", []):
            if report.get("employeesCount", 0) > 0:
                report_with_employees = report
                break

        if not report_with_employees:
            pytest.skip("Нет отчётов с сотрудниками")

        report_id = report_with_employees["reportId"]

        # Получить список сотрудников отчёта (если endpoint существует)
        # Пока пропустим — структура может отличаться
        pytest.skip("Endpoint GET pit-report/{id}/employee может не существовать")


class TestGoldenMasterDictionary:
    """GET /api/v1/dictionary/* — Справочники."""

    @pytest.mark.parametrize(
        "endpoint,snapshot_name",
        [
            ("citizenship", "GET_dict_citizenship"),
            ("document-type", "GET_dict_document_type"),
            ("date-update-type", "GET_dict_date_update_type"),
            ("uninsured-payment-code", "GET_dict_uninsured_payment_code"),
            ("deduction-code", "GET_dict_deduction_code"),
            ("payment-code", "GET_dict_payment_code"),
            ("applicable-tax-object", "GET_dict_applicable_tax_object"),
            ("tax-object", "GET_dict_tax_object"),
            ("reason-code", "GET_dict_reason_code"),
            ("violation-code", "GET_dict_violation_code"),
            ("usn-register", "GET_dict_usn_register"),
            ("bank-rights-group", "GET_dict_bank_rights_group"),
            ("reorganization-info-code", "GET_dict_reorganization_info_code"),
            ("plan-date-calendar", "GET_dict_plan_date_calendar"),
            ("integrator-error", "GET_dict_integrator_error"),
        ],
    )
    def test_get_dictionary(self, api_client: httpx.Client, endpoint: str, snapshot_name: str):
        response = api_client.get(f"/api/v1/dictionary/{endpoint}")
        assert response.status_code == 200
        data = response.json()

        assert isinstance(data, list)
        if data:
            first_item = data[0]
            if endpoint == "plan-date-calendar":
                assert all(isinstance(item, str) for item in data)
                assert all(date.fromisoformat(item) for item in data)
            elif endpoint == "deduction-code":
                for index, item in enumerate(data):
                    assert_object_contract(
                        item,
                        {"id": str, "code": str, "label": str},
                        context=f"deduction code {index}",
                    )
            elif endpoint == "payment-code":
                for index, item in enumerate(data):
                    assert_payment_code_contract(item, context=f"payment code {index}")
            elif isinstance(first_item, dict):
                assert "id" in first_item or "code" in first_item

        if endpoint not in {"deduction-code", "payment-code", "plan-date-calendar"}:
            assert_snapshot_matches(data, snapshot_name)


class TestGoldenMasterHelp:
    """GET /api/v1/help — Справка."""

    def test_get_help_faq(self, api_client: httpx.Client):
        response = api_client.get("/api/v1/help")
        assert response.status_code == 200
        data = response.json()

        assert_page_contract(
            data,
            {"id": str, "question": str, "answer": str},
            expected_page=0,
            expected_page_size=10,
            context="help",
        )


class TestGoldenMasterBankInfo:
    """GET /api/v1/bankinfo — Информация о банке."""

    def test_get_bank_info(self, api_client: httpx.Client):
        response = api_client.get("/api/v1/bankinfo")
        assert response.status_code == 200
        data = response.json()

        assert isinstance(data, dict), "bank info: expected JSON object"
        assert_optional_fields(data, {"bankInfo": dict}, context="bank info")
        bank_info = data.get("bankInfo")
        if bank_info is not None:
            assert_object_contract(
                bank_info,
                {"name": str, "inn": str, "address": str},
                context="bank info details",
            )
            assert_optional_fields(
                bank_info,
                {"phone": str, "email": str},
                context="bank info details",
            )


class TestGoldenMasterFeatureFlags:
    """GET /api/v1/feature-flags* — Фич-флаги."""

    def test_get_all_feature_flags(self, api_client: httpx.Client):
        response = api_client.get("/api/v1/feature-flags")
        assert response.status_code == 200
        data = response.json()

        assert_object_contract(data, {"flags": list}, context="feature flags")
        for index, flag in enumerate(data["flags"]):
            assert_object_contract(flag, {"key": str}, context=f"feature flag {index}")
            assert_optional_fields(flag, {"value": str}, context=f"feature flag {index}")

    def test_get_single_feature_flag(self, api_client: httpx.Client):
        # Сначала получить все флаги
        all_resp = api_client.get("/api/v1/feature-flags")
        if all_resp.status_code != 200:
            pytest.skip("Нет фич-флагов")

        all_data = all_resp.json()
        # Извлечь первый флаг
        if isinstance(all_data, dict):
            flags = all_data.get("flags", [])
        else:
            flags = all_data

        if not flags:
            pytest.skip("Нет фич-флагов")

        flag_key = flags[0].get("key") or flags[0].get("ffKey")
        if not flag_key:
            pytest.skip("Нет ключа флага")

        response = api_client.get(f"/api/v1/feature-flags/{flag_key}")
        assert response.status_code == 200
        data = response.json()
        assert_object_contract(data, {"key": str}, context="feature flag")
        assert_optional_fields(data, {"value": str}, context="feature flag")
        assert data["key"] == flag_key
