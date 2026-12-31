"""Tests for exact message request correlation and polling."""

from __future__ import annotations

from typing import Any

import pytest

from tests.api import test_message_requests_response as under_test


class _FakeResult:
    def __init__(self, row: dict[str, Any] | None = None, rows: list[dict[str, Any]] | None = None) -> None:
        self._row = row
        self._rows = rows or []

    def mappings(self) -> _FakeResult:
        return self

    def first(self) -> dict[str, Any] | None:
        return self._row

    def all(self) -> list[dict[str, Any]]:
        return self._rows


class _FakeSession:
    def __init__(self, rows: list[dict[str, Any] | None | list[dict[str, Any]]]) -> None:
        self._rows = list(rows)
        self.executions: list[tuple[str, dict[str, Any]]] = []

    def __enter__(self) -> _FakeSession:
        return self

    def __exit__(self, *_exc_info: object) -> None:
        return None

    def execute(self, query: Any, params: dict[str, Any]) -> _FakeResult:
        if not self._rows:
            raise AssertionError("Unexpected execute() call in fake session")
        self.executions.append((str(query), params))
        payload = self._rows.pop(0)
        if isinstance(payload, list):
            return _FakeResult(rows=payload)
        return _FakeResult(row=payload)


class _FakeDatabase:
    def __init__(self, rows: list[dict[str, Any] | None | list[dict[str, Any]]]) -> None:
        self._session = _FakeSession(rows)

    def session(self) -> _FakeSession:
        return self._session


def test_wait_for_message_request_polls_until_exact_row_reaches_expected_status(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db = _FakeDatabase(
        [
            None,
            {"id": "req-42", "status": "SUCCESS", "response_body": {"type": "RESULT"}},
        ]
    )
    sleeps: list[float] = []
    monotonic_values = iter([0.0, 0.0, 1.0])

    monkeypatch.setattr(under_test.time, "monotonic", lambda: next(monotonic_values))
    monkeypatch.setattr(under_test.time, "sleep", sleeps.append)

    row = under_test.wait_for_message_request(
        db,
        "req-42",
        expected_statuses=("SUCCESS",),
        timeout=2,
    )

    assert row["id"] == "req-42"
    assert row["status"] == "SUCCESS"
    assert sleeps == [under_test.MESSAGE_REQUEST_POLL_INTERVAL_SECONDS]
    assert db._session.executions == [
        (db._session.executions[0][0], {"request_id": "req-42"}),
        (db._session.executions[1][0], {"request_id": "req-42"}),
    ]
    assert all("WHERE id = :request_id" in query for query, _ in db._session.executions)


def test_wait_for_message_request_rejects_newer_unrelated_row(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db = _FakeDatabase(
        [
            {"id": "req-other", "status": "SUCCESS", "response_body": {"type": "RESULT"}},
            {"id": "req-owned", "status": "SUCCESS", "response_body": {"type": "RESULT"}},
        ]
    )
    sleeps: list[float] = []
    monotonic_values = iter([0.0, 0.0, 1.0])

    monkeypatch.setattr(under_test.time, "monotonic", lambda: next(monotonic_values))
    monkeypatch.setattr(under_test.time, "sleep", sleeps.append)

    row = under_test.wait_for_message_request(
        db,
        "req-owned",
        expected_statuses=("SUCCESS",),
        timeout=2,
    )

    assert row["id"] == "req-owned"
    assert sleeps == [under_test.MESSAGE_REQUEST_POLL_INTERVAL_SECONDS]


def test_wait_for_message_request_timeout_mentions_request_id_and_statuses(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db = _FakeDatabase([None])
    monotonic_values = iter([10.0, 10.0, 11.0])

    monkeypatch.setattr(under_test.time, "monotonic", lambda: next(monotonic_values))
    monkeypatch.setattr(under_test.time, "sleep", lambda _seconds: None)

    with pytest.raises(pytest.fail.Exception, match="req-timeout") as exc_info:
        under_test.wait_for_message_request(
            db,
            "req-timeout",
            expected_statuses=("SUCCESS", "ERROR"),
            timeout=1,
        )

    assert "SUCCESS" in str(exc_info.value)
    assert "ERROR" in str(exc_info.value)


def test_wait_for_message_request_normalizes_status_before_matching(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db = _FakeDatabase(
        [
            {"id": "req-normalized", "status": " success ", "response_body": {"type": "RESULT"}},
        ]
    )
    monotonic_values = iter([0.0, 0.0])

    monkeypatch.setattr(under_test.time, "monotonic", lambda: next(monotonic_values))
    monkeypatch.setattr(under_test.time, "sleep", lambda _seconds: None)

    row = under_test.wait_for_message_request(
        db,
        "req-normalized",
        expected_statuses=("SUCCESS",),
        timeout=1,
    )

    assert row["status"] == " success "


def test_get_new_message_request_id_ignores_stale_rows() -> None:
    db = _FakeDatabase(
        [
            [
                {"id": "req-new", "status": "IN_PROGRESS", "response_body": None, "created_date": "2026-07-13"},
                {
                    "id": "req-stale",
                    "status": "SUCCESS",
                    "response_body": {"type": "RESULT"},
                    "created_date": "2026-07-12",
                },
            ]
        ]
    )

    request_id = under_test._get_new_message_request_id(
        db,
        "900000000212",
        existing_request_ids={"req-stale"},
    )

    assert request_id == "req-new"


def test_get_new_message_request_id_fails_when_no_new_rows() -> None:
    db = _FakeDatabase(
        [
            [
                {
                    "id": "req-stale",
                    "status": "SUCCESS",
                    "response_body": {"type": "RESULT"},
                    "created_date": "2026-07-12",
                },
            ]
        ]
    )

    with pytest.raises(pytest.fail.Exception, match="Correlation gap") as exc_info:
        under_test._get_new_message_request_id(
            db,
            "900000000212",
            existing_request_ids={"req-stale"},
        )

    assert "expected exactly one new" in str(exc_info.value)
    assert "found 0" in str(exc_info.value)


def test_get_new_message_request_id_fails_when_multiple_new_rows() -> None:
    db = _FakeDatabase(
        [
            [
                {"id": "req-new-1", "status": "IN_PROGRESS", "response_body": None, "created_date": "2026-07-13"},
                {"id": "req-new-2", "status": "IN_PROGRESS", "response_body": None, "created_date": "2026-07-13"},
            ]
        ]
    )

    with pytest.raises(pytest.fail.Exception, match="Correlation gap") as exc_info:
        under_test._get_new_message_request_id(
            db,
            "900000000212",
            existing_request_ids=set(),
        )

    assert "expected exactly one new" in str(exc_info.value)
    assert "found 2" in str(exc_info.value)


def _is_valid_ip_inn(inn: str) -> bool:
    if len(inn) != 12 or not inn.isdigit():
        return False

    digits = [int(char) for char in inn]
    check11 = sum(value * weight for value, weight in zip(digits[:10], (7, 2, 4, 10, 3, 5, 9, 4, 6, 8), strict=True))
    check11 = check11 % 11 % 10
    check12 = sum(value * weight for value, weight in zip(digits[:11], (3, 7, 2, 4, 10, 3, 5, 9, 4, 6, 8), strict=True))
    check12 = check12 % 11 % 10
    return digits[10] == check11 and digits[11] == check12


def test_make_unique_invalid_inn_returns_unique_checksum_invalid_12_digit_values() -> None:
    generated = [under_test._make_unique_invalid_inn() for _ in range(25)]

    assert all(len(inn) == 12 and inn.isdigit() for inn in generated)
    assert len(set(generated)) == len(generated)
    assert all(not _is_valid_ip_inn(inn) for inn in generated)
