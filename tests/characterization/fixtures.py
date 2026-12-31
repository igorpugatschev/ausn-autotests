"""Ownership helpers for mutable characterization tests."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from copy import deepcopy
from typing import Any
from typing import Protocol
from uuid import uuid4

import pytest


CONTACT_FIELDS = ("phone", "email")
OPERATION_ID_FIELDS = ("operationId", "id", "docNo")


class CharacterizationResponse(Protocol):
    status_code: int

    def json(self) -> dict[str, Any]: ...


class CharacterizationClient(Protocol):
    def get(self, url: str, **kwargs: Any) -> CharacterizationResponse: ...

    def post(self, url: str, json: dict[str, Any], **kwargs: Any) -> CharacterizationResponse: ...

    def put(self, url: str, json: dict[str, Any] | None = None, **kwargs: Any) -> CharacterizationResponse: ...

    def delete(self, url: str, **kwargs: Any) -> CharacterizationResponse: ...


def _unique_digits(prefix: str, total_length: int) -> str:
    suffix_length = total_length - len(prefix)
    return f"{prefix}{uuid4().int % (10**suffix_length):0{suffix_length}d}"


def _employee_payload() -> dict[str, Any]:
    marker = uuid4().hex[:10]
    return {
        "lastName": f"GM{marker}",
        "firstName": "Test",
        "patronymic": "Owned",
        "birthDate": "1990-01-01",
        "gender": "MALE",
        "snils": _unique_digits("9", 11),
        "inn": _unique_digits("79", 12),
        "phone": _unique_digits("7", 11),
        "email": f"qa-gm-employee-{marker}@example.com",
    }


def _response_id(response: CharacterizationResponse) -> str:
    body = response.json()
    entity_id = body.get("id") or body.get("employeeId") or body.get("reportId")
    if not entity_id:
        pytest.skip("Ответ создания не содержит ID owned-сущности")
    return str(entity_id)


def _operation_id(item: dict[str, Any]) -> str | None:
    for field in OPERATION_ID_FIELDS:
        value = item.get(field)
        if value:
            return str(value)
    return None


def _operation_markup_payload(detail: dict[str, Any]) -> dict[str, Any] | None:
    trace_id = detail.get("traceId")
    body = detail.get("body")
    if not trace_id or not isinstance(body, dict):
        return None

    markup_items = body.get("markupItems")
    if not isinstance(markup_items, list):
        return None

    return {"traceId": trace_id, "body": {"markupItems": deepcopy(markup_items)}}


def _operation_mutation_payload(detail: dict[str, Any]) -> dict[str, Any] | None:
    payload = _operation_markup_payload(detail)
    if payload is None:
        return None

    markup_items = payload["body"]["markupItems"]
    if not markup_items or not isinstance(markup_items[0], dict):
        return None

    first_item = markup_items[0]
    original_code = str(first_item.get("taxBaseCode", ""))
    first_item["taxBaseCode"] = "3" if original_code == "5" else "5"
    return payload


@contextmanager
def owned_employee(api_client: CharacterizationClient) -> Iterator[str]:
    """Create an employee owned by the test and delete it in cleanup."""
    create_resp = api_client.post("/api/v1/employee", json=_employee_payload())
    if create_resp.status_code == 404:
        pytest.skip("POST /api/v1/employee не развёрнут")
    if create_resp.status_code not in (200, 201):
        pytest.skip(f"Не удалось создать owned-сотрудника: HTTP {create_resp.status_code}")

    employee_id = _response_id(create_resp)
    try:
        yield employee_id
    finally:
        api_client.delete(f"/api/v1/employee/{employee_id}")


@contextmanager
def owned_pit_report(api_client: CharacterizationClient) -> Iterator[str]:
    """Create a PIT report owned by the test and delete it in cleanup."""
    create_resp = api_client.post("/api/v1/pit-report", json={})
    if create_resp.status_code == 404:
        pytest.skip("POST /api/v1/pit-report не развёрнут")
    if create_resp.status_code == 409:
        pytest.skip("POST /api/v1/pit-report вернул 409; owned PIT-отчёт создать нельзя")
    if create_resp.status_code not in (200, 201):
        pytest.skip(f"Не удалось создать owned PIT-отчёт: HTTP {create_resp.status_code}")

    report_id = _response_id(create_resp)
    try:
        yield report_id
    finally:
        api_client.delete(f"/api/v1/pit-report/{report_id}")


@contextmanager
def restored_taxpayer_contacts(api_client: CharacterizationClient) -> Iterator[dict[str, str]]:
    """Snapshot taxpayer contacts and restore them after the test."""
    snapshot_resp = api_client.get("/api/v1/taxpayer")
    if snapshot_resp.status_code != 200:
        pytest.skip(f"Не удалось получить taxpayer snapshot: HTTP {snapshot_resp.status_code}")

    snapshot_body = snapshot_resp.json()
    restore_payload = {field: snapshot_body.get(field) for field in CONTACT_FIELDS}
    marker = uuid4().hex[:10]
    update_payload = {
        "phone": _unique_digits("7", 11),
        "email": f"qa-gm-taxpayer-{marker}@example.com",
    }
    try:
        yield update_payload
    finally:
        api_client.put("/api/v1/taxpayer", json=restore_payload)


@contextmanager
def restored_operation_markup(api_client: CharacterizationClient) -> Iterator[tuple[str, dict[str, Any]]]:
    """Snapshot editable operation markup and restore the exact markup after the test."""
    list_resp = api_client.get("/api/v1/operation/recent", params={"page": 0, "pageSize": 20})
    if list_resp.status_code != 200:
        pytest.skip(f"Не удалось получить operation snapshot: HTTP {list_resp.status_code}")

    for item in list_resp.json().get("content", []):
        if not isinstance(item, dict):
            continue

        operation_id = _operation_id(item)
        if operation_id is None:
            continue

        detail_resp = api_client.get(f"/api/v1/operation/{operation_id}")
        if detail_resp.status_code != 200:
            continue

        detail_body = detail_resp.json()
        if detail_body.get("canBeEdited") is not True:
            continue

        restore_payload = _operation_markup_payload(detail_body)
        update_payload = _operation_mutation_payload(detail_body)
        if restore_payload is None or update_payload is None:
            continue

        try:
            yield operation_id, update_payload
        finally:
            api_client.put(f"/api/v1/operation/{operation_id}", json=restore_payload)
        return

    pytest.skip(
        "Нет editable операции с operationId/id/docNo, traceId и body.markupItems для точного restore разметки",
    )


@contextmanager
def restored_notification_status(api_client: CharacterizationClient) -> Iterator[str]:
    """Snapshot notification status and restore it after the test."""
    list_resp = api_client.get("/api/v1/notification", params={"page": 0, "pageSize": 20})
    if list_resp.status_code != 200:
        pytest.skip(f"Не удалось получить notification snapshot: HTTP {list_resp.status_code}")

    notification: dict[str, Any] | None = None
    for item in list_resp.json().get("content", []):
        if item.get("id") and item.get("status"):
            notification = item
            break

    if notification is None:
        pytest.skip("Нет уведомления с ID и status для restore")

    notification_id = str(notification["id"])
    original_status = str(notification["status"])
    try:
        yield notification_id
    finally:
        api_client.put(f"/api/v1/notification/{notification_id}/status/{original_status}")
