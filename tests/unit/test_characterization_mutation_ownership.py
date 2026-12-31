"""Tests for characterization mutation ownership and cleanup."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest

from tests.characterization.fixtures import owned_employee
from tests.characterization.fixtures import owned_pit_report
from tests.characterization.fixtures import restored_notification_status
from tests.characterization.fixtures import restored_operation_markup
from tests.characterization.fixtures import restored_taxpayer_contacts


@dataclass
class _FakeResponse:
    status_code: int
    payload: dict[str, Any] | None = None
    text: str = "{}"

    def json(self) -> dict[str, Any]:
        return self.payload or {}


class _FakeClient:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, dict[str, Any] | None]] = []

    def get(self, url: str, **_kwargs: Any) -> _FakeResponse:
        self.calls.append(("GET", url, None))
        if url == "/api/v1/notification":
            return _FakeResponse(
                200,
                {"content": [{"id": "notification-owned-1", "status": "UNACKNOWLEDGED"}]},
            )
        if url == "/api/v1/operation/recent":
            return _FakeResponse(200, {"content": [{"operationId": "operation-owned-1"}]})
        if url == "/api/v1/operation/operation-owned-1":
            return _FakeResponse(
                200,
                {
                    "operationId": "operation-owned-1",
                    "traceId": "trace-owned-1",
                    "canBeEdited": True,
                    "body": {
                        "markupItems": [
                            {"taxBaseCode": "5", "taxBaseAmount": 100.0, "categoryCode": "0"},
                        ],
                    },
                },
            )
        return _FakeResponse(200, {"phone": "70000000000", "email": "old@example.com"})

    def post(self, url: str, json: dict[str, Any], **_kwargs: Any) -> _FakeResponse:
        self.calls.append(("POST", url, json))
        if url == "/api/v1/pit-report":
            return _FakeResponse(201, {"id": "pit-report-owned-1"})
        return _FakeResponse(201, {"id": "employee-owned-1"})

    def put(self, url: str, json: dict[str, Any] | None = None, **_kwargs: Any) -> _FakeResponse:
        self.calls.append(("PUT", url, json))
        return _FakeResponse(200, {})

    def delete(self, url: str, **_kwargs: Any) -> _FakeResponse:
        self.calls.append(("DELETE", url, None))
        return _FakeResponse(204, {})


def _fail_inside_owned_employee(client: _FakeClient) -> None:
    with owned_employee(client) as employee_id:
        assert employee_id == "employee-owned-1"
        raise AssertionError("force failure")


def _fail_inside_restored_taxpayer_contacts(client: _FakeClient) -> None:
    with restored_taxpayer_contacts(client) as update_payload:
        assert update_payload["email"].endswith("@example.com")
        raise AssertionError("force failure")


def _fail_inside_owned_pit_report(client: _FakeClient) -> None:
    with owned_pit_report(client) as report_id:
        assert report_id == "pit-report-owned-1"
        raise AssertionError("force failure")


def _fail_inside_restored_notification_status(client: _FakeClient) -> None:
    with restored_notification_status(client) as notification_id:
        assert notification_id == "notification-owned-1"
        raise AssertionError("force failure")


def _fail_inside_restored_operation_markup(client: _FakeClient) -> None:
    with restored_operation_markup(client) as (operation_id, update_payload):
        assert operation_id == "operation-owned-1"
        assert update_payload["traceId"] == "trace-owned-1"
        assert update_payload["body"]["markupItems"][0]["taxBaseCode"] != "5"
        raise AssertionError("force failure")


def test_owned_employee_deletes_created_id_when_assertion_fails() -> None:
    client = _FakeClient()

    with pytest.raises(AssertionError, match="force failure"):
        _fail_inside_owned_employee(client)

    assert ("DELETE", "/api/v1/employee/employee-owned-1", None) in client.calls


def test_restored_taxpayer_contacts_restores_snapshot_when_assertion_fails() -> None:
    client = _FakeClient()

    with pytest.raises(AssertionError, match="force failure"):
        _fail_inside_restored_taxpayer_contacts(client)

    assert client.calls[-1] == (
        "PUT",
        "/api/v1/taxpayer",
        {"phone": "70000000000", "email": "old@example.com"},
    )


def test_owned_pit_report_deletes_created_id_when_assertion_fails() -> None:
    client = _FakeClient()

    with pytest.raises(AssertionError, match="force failure"):
        _fail_inside_owned_pit_report(client)

    assert ("DELETE", "/api/v1/pit-report/pit-report-owned-1", None) in client.calls


def test_restored_notification_status_restores_snapshot_when_assertion_fails() -> None:
    client = _FakeClient()

    with pytest.raises(AssertionError, match="force failure"):
        _fail_inside_restored_notification_status(client)

    assert client.calls[-1] == (
        "PUT",
        "/api/v1/notification/notification-owned-1/status/UNACKNOWLEDGED",
        None,
    )


def test_restored_operation_markup_restores_exact_markup_when_assertion_fails() -> None:
    client = _FakeClient()

    with pytest.raises(AssertionError, match="force failure"):
        _fail_inside_restored_operation_markup(client)

    assert client.calls[-1] == (
        "PUT",
        "/api/v1/operation/operation-owned-1",
        {
            "traceId": "trace-owned-1",
            "body": {
                "markupItems": [
                    {"taxBaseCode": "5", "taxBaseAmount": 100.0, "categoryCode": "0"},
                ],
            },
        },
    )
