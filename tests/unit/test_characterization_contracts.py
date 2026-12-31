"""Behavioral tests for safe characterization contracts."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path
from typing import Any
from typing import ClassVar
from typing import cast
from uuid import UUID

import pytest

import tests.characterization.conftest as characterization_conftest
import tests.characterization.test_error_responses as error_responses
from tests.characterization.test_golden_master_get import assert_application_item_contract
from tests.characterization.test_golden_master_get import assert_code_description_list
from tests.characterization.test_golden_master_get import assert_nullable_fields
from tests.characterization.test_golden_master_get import assert_object_contract
from tests.characterization.test_golden_master_get import assert_optional_fields
from tests.characterization.test_golden_master_get import assert_page_contract
from tests.characterization.test_golden_master_get import assert_payment_code_contract
from tests.characterization.test_golden_master_get import assert_string_list
from tests.characterization.test_golden_master_get import select_operation_id


class _ManagedCharacterizationConfig:
    def __init__(self, run_managed: bool) -> None:
        self.run_managed = run_managed

    def getoption(self, name: str) -> bool:
        assert name == "--run-managed-characterization"
        return self.run_managed


class _ManagedCharacterizationItem:
    def __init__(self, *, managed: bool) -> None:
        self.keywords = {"managed_characterization": True} if managed else {}
        self.markers: list[pytest.MarkDecorator] = []

    def add_marker(self, marker: pytest.MarkDecorator) -> None:
        self.markers.append(marker)


def test_managed_characterization_is_skipped_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("AUSN_QA_RUN_MANAGED_CHARACTERIZATION", raising=False)
    managed_item = _ManagedCharacterizationItem(managed=True)
    safe_item = _ManagedCharacterizationItem(managed=False)

    characterization_conftest.pytest_collection_modifyitems(
        cast(pytest.Config, _ManagedCharacterizationConfig(run_managed=False)),
        cast(list[pytest.Item], [managed_item, safe_item]),
    )

    assert [marker.name for marker in managed_item.markers] == ["skip"]
    assert safe_item.markers == []


@pytest.mark.parametrize(
    ("run_managed", "environment_value"),
    [(True, None), (False, "true")],
)
def test_managed_characterization_opt_in_does_not_skip(
    monkeypatch: pytest.MonkeyPatch,
    run_managed: bool,
    environment_value: str | None,
) -> None:
    if environment_value is None:
        monkeypatch.delenv("AUSN_QA_RUN_MANAGED_CHARACTERIZATION", raising=False)
    else:
        monkeypatch.setenv("AUSN_QA_RUN_MANAGED_CHARACTERIZATION", environment_value)
    managed_item = _ManagedCharacterizationItem(managed=True)

    characterization_conftest.pytest_collection_modifyitems(
        cast(pytest.Config, _ManagedCharacterizationConfig(run_managed=run_managed)),
        cast(list[pytest.Item], [managed_item]),
    )

    assert managed_item.markers == []


def test_assert_object_contract_checks_required_keys_and_types() -> None:
    assert_object_contract(
        {"id": "value", "enabled": True},
        {"id": str, "enabled": bool},
        context="feature flag",
    )

    with pytest.raises(AssertionError, match=r"feature flag.*missing.*enabled"):
        assert_object_contract({"id": "value"}, {"id": str, "enabled": bool}, context="feature flag")

    with pytest.raises(AssertionError, match=r"feature flag\.enabled.*bool"):
        assert_object_contract(
            {"id": "value", "enabled": "true"},
            {"id": str, "enabled": bool},
            context="feature flag",
        )


def test_assert_page_contract_checks_metadata_and_every_item() -> None:
    page = {
        "content": [{"operationId": "00000000-0000-0000-0000-000000000001"}],
        "currentPage": 0,
        "pageSize": 5,
        "totalPages": 1,
        "totalItems": 1,
    }

    assert_page_contract(
        page,
        {"operationId": str},
        expected_page=0,
        expected_page_size=5,
        context="operations",
    )

    with pytest.raises(AssertionError, match=r"operations item 0.*operationId"):
        assert_page_contract(
            {**page, "content": [{}]},
            {"operationId": str},
            expected_page=0,
            expected_page_size=5,
            context="operations",
        )

    with pytest.raises(AssertionError, match=r"operations.*totalItems"):
        assert_page_contract(
            {key: value for key, value in page.items() if key != "totalItems"},
            expected_page=0,
            expected_page_size=5,
            context="operations",
        )


@pytest.mark.parametrize(
    ("override", "message"),
    [
        ({"currentPage": 1}, "currentPage"),
        ({"pageSize": 10}, "pageSize"),
        ({"totalItems": 6, "totalPages": 1}, "totalPages"),
        ({"currentPage": True}, "currentPage"),
        ({"totalItems": False}, "totalItems"),
    ],
)
def test_assert_page_contract_rejects_invalid_metadata(override: dict[str, object], message: str) -> None:
    page = {
        "content": [],
        "currentPage": 0,
        "pageSize": 5,
        "totalPages": 0,
        "totalItems": 0,
        **override,
    }

    with pytest.raises(AssertionError, match=message):
        assert_page_contract(page, expected_page=0, expected_page_size=5, context="operations")


def test_assert_page_contract_rejects_content_larger_than_page_size() -> None:
    page = {
        "content": [{"id": str(index)} for index in range(6)],
        "currentPage": 0,
        "pageSize": 5,
        "totalPages": 2,
        "totalItems": 6,
    }

    with pytest.raises(AssertionError, match="content length"):
        assert_page_contract(page, expected_page=0, expected_page_size=5, context="operations")


@pytest.mark.parametrize(
    ("page", "message"),
    [
        (
            {
                "content": [],
                "currentPage": 0,
                "pageSize": 5,
                "totalPages": 0,
                "totalItems": -1,
            },
            "totalItems must be non-negative",
        ),
        (
            {
                "content": [{"id": "1"}],
                "currentPage": 0,
                "pageSize": 5,
                "totalPages": 0,
                "totalItems": 0,
            },
            "totalItems must cover returned content",
        ),
        (
            {
                "content": [{"id": str(index)} for index in range(4)],
                "currentPage": 0,
                "pageSize": 5,
                "totalPages": 2,
                "totalItems": 6,
            },
            "non-final page must contain pageSize items",
        ),
        (
            {
                "content": [],
                "currentPage": 1,
                "pageSize": 5,
                "totalPages": 2,
                "totalItems": 6,
            },
            "final page content length is inconsistent",
        ),
    ],
)
def test_assert_page_contract_rejects_inconsistent_item_counts(
    page: dict[str, object],
    message: str,
) -> None:
    with pytest.raises(AssertionError, match=message):
        assert_page_contract(
            page,
            expected_page=cast(int, page["currentPage"]),
            expected_page_size=5,
            context="operations",
        )


@pytest.mark.parametrize("value", [True, False])
def test_numeric_contract_rejects_bool(value: bool) -> None:
    with pytest.raises(AssertionError, match="amount"):
        assert_object_contract({"amount": value}, {"amount": (int, float)}, context="operation")


def test_nullable_fields_require_declared_key_and_validate_non_null_value() -> None:
    assert_nullable_fields({"amount": None}, {"amount": (int, float)}, context="operation body")
    assert_nullable_fields({"amount": 10.5}, {"amount": (int, float)}, context="operation body")

    with pytest.raises(AssertionError, match=r"missing.*amount"):
        assert_nullable_fields({}, {"amount": (int, float)}, context="operation body")

    with pytest.raises(AssertionError, match="amount"):
        assert_nullable_fields({"amount": True}, {"amount": (int, float)}, context="operation body")


def test_optional_fields_allow_missing_or_null_and_validate_present_value() -> None:
    assert_optional_fields({}, {"paidSum": (int, float)}, context="accrual card")
    assert_optional_fields({"paidSum": None}, {"paidSum": (int, float)}, context="accrual card")
    assert_optional_fields({"paidSum": 10}, {"paidSum": (int, float)}, context="accrual card")

    with pytest.raises(AssertionError, match="paidSum"):
        assert_optional_fields({"paidSum": True}, {"paidSum": (int, float)}, context="accrual card")


def test_typed_collections_accept_empty_lists() -> None:
    assert_string_list([], context="roles")
    assert_code_description_list([], context="violations")
    assert_payment_code_contract(
        {"id": "code-id", "code": "1010", "name": "Payment", "allowedDeductions": []},
        context="payment code",
    )


def test_string_collection_rejects_non_string_item() -> None:
    with pytest.raises(AssertionError, match="expected str"):
        assert_string_list(["USER", 1], context="roles")
    assert_application_item_contract(
        {
            "id": "application-id",
            "type": "REGISTRATION_APPLICATION",
            "createAt": "2026-01-01T00:00:00Z",
            "status": "SUCCESS",
            "requestInfo": {"violationCodes": []},
            "responseInfo": {
                "cancelable": False,
                "possibleRegistrationNextMonthDateList": [],
                "successViolations": [],
                "refusalToAccept": [],
                "integratorErrors": [],
            },
        },
        context="application",
    )


def test_common_code_description_accepts_missing_description() -> None:
    assert_code_description_list(
        [{"code": "702"}],
        context="common violations",
        require_description=False,
    )


def test_application_code_description_rejects_missing_description() -> None:
    with pytest.raises(AssertionError, match="description"):
        assert_code_description_list(
            [{"code": "702"}],
            context="application violations",
            require_description=True,
        )


@pytest.mark.parametrize(
    "nested_fields",
    [
        {"requestInfo": {"violationCodes": [1]}},
        {"requestInfo": {"ieInfo": {"lastName": 1}}},
        {"requestInfo": {"leInfo": {"kpp": False}}},
        {"cancellation": {"status": 1}},
        {"responseInfo": {}},
        {"responseInfo": {"cancelable": "false"}},
        {"responseInfo": {"cancelable": False, "integratorErrors": [1]}},
        {"responseInfo": {"cancelable": False, "successViolations": [{"code": "702"}]}},
    ],
)
def test_application_contract_rejects_malformed_nested_dto(nested_fields: dict[str, object]) -> None:
    application = {
        "id": "application-id",
        "type": "REGISTRATION_APPLICATION",
        "createAt": "2026-01-01T00:00:00Z",
        "status": "SUCCESS",
        **nested_fields,
    }

    with pytest.raises(AssertionError):
        assert_application_item_contract(application, context="application")


@pytest.mark.parametrize(
    "value",
    [
        ["not-an-object"],
        [{"description": "Violation"}],
        [{"code": 702, "description": "Violation"}],
        [{"code": "702", "description": 702}],
    ],
)
def test_code_description_collection_rejects_malformed_items(value: list[object]) -> None:
    with pytest.raises(AssertionError):
        assert_code_description_list(value, context="violations", require_description=False)


@pytest.mark.parametrize(
    "allowed_deductions",
    [["610"], [{"code": "610"}], [{"code": 610, "name": "Deduction"}]],
)
def test_payment_code_contract_rejects_malformed_allowed_deductions(allowed_deductions: list[object]) -> None:
    with pytest.raises(AssertionError):
        assert_payment_code_contract(
            {"id": "code-id", "code": "1010", "name": "Payment", "allowedDeductions": allowed_deductions},
            context="payment code",
        )


def test_select_operation_id_uses_uuid_operation_id_not_doc_number() -> None:
    operation_id = "10000000-0000-0000-0000-000000000001"
    page = {"content": [{"operationId": operation_id, "docNo": "doc-001"}]}

    assert select_operation_id(page) == UUID(operation_id)

    with pytest.raises(AssertionError, match="operationId"):
        select_operation_id({"content": [{"docNo": "doc-001"}]})

    with pytest.raises(AssertionError, match="valid UUID"):
        select_operation_id({"content": [{"operationId": "doc-001"}]})


def test_unauthorized_cases_reference_existing_stable_snapshots() -> None:
    snapshot_dir = Path(error_responses.__file__).parent / "snapshots"
    snapshot_ids = [case.snapshot_id for case in error_responses.UNAUTHORIZED_CASES]

    assert len(snapshot_ids) == 9
    assert len(snapshot_ids) == len(set(snapshot_ids))
    assert all("без_токена" in snapshot_id for snapshot_id in snapshot_ids)
    assert all((snapshot_dir / f"{snapshot_id}.json").is_file() for snapshot_id in snapshot_ids)


class _ClosableClient:
    instances: ClassVar[list[_ClosableClient]] = []

    def __init__(self, **kwargs: object) -> None:
        self.kwargs = kwargs
        self.closed = False
        self.instances.append(self)

    def close(self) -> None:
        self.closed = True


@pytest.mark.parametrize(
    ("fixture", "args"),
    [
        (characterization_conftest.api_client, ("http://example.test", "registered-token")),
        (characterization_conftest.api_client_unregistered, ("http://example.test", "unregistered-token")),
    ],
)
def test_session_client_fixtures_close_clients(
    monkeypatch: pytest.MonkeyPatch,
    fixture: object,
    args: tuple[str, str],
) -> None:
    _ClosableClient.instances.clear()
    monkeypatch.setattr(characterization_conftest.httpx, "Client", _ClosableClient)
    fixture_body = cast(Any, fixture).__wrapped__

    generator = cast(Generator[_ClosableClient, None, None], fixture_body(*args))
    client = next(generator)
    assert client.closed is False
    with pytest.raises(StopIteration):
        next(generator)
    assert client.closed is True
