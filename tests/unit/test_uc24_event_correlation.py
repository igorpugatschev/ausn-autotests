"""Tests for UC24 event correlation, restoration, and cleanup."""

from __future__ import annotations

from datetime import UTC
from datetime import datetime
from typing import Any

import pytest

from tests.api import test_uc24_auto_unbind as uc24


def test_external_wait_polls_only_created_event_id_with_monotonic(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    sleeps: list[int] = []
    monotonic_values = iter([0.0, 0.0, 1.0])

    def fake_get_process(_core_db_session: object, event_id: str) -> dict[str, Any] | None:
        calls.append(event_id)
        if len(calls) == 2:
            return {"source_event_id": event_id, "status": "SUCCESS"}
        return None

    monkeypatch.setattr(uc24, "_get_external_auto_unbind_process", fake_get_process)
    monkeypatch.setattr(uc24.time, "monotonic", lambda: next(monotonic_values))
    monkeypatch.setattr(uc24.time, "sleep", sleeps.append)

    process = uc24._wait_for_external_auto_unbind_process(
        object(),
        "event-owned-123",
        timeout=2,
        interval=1,
        expected_statuses=("SUCCESS",),
    )

    assert process["source_event_id"] == "event-owned-123"
    assert calls == ["event-owned-123", "event-owned-123"]
    assert sleeps == [1]


def test_external_wait_failure_mentions_created_event_id(monkeypatch: pytest.MonkeyPatch) -> None:
    monotonic_values = iter([0.0, 0.0, 2.0])

    monkeypatch.setattr(uc24, "_get_external_auto_unbind_process", lambda *_args: None)
    monkeypatch.setattr(uc24.time, "monotonic", lambda: next(monotonic_values))
    monkeypatch.setattr(uc24.time, "sleep", lambda _interval: None)

    with pytest.raises(pytest.fail.Exception, match="event-owned-timeout"):
        uc24._wait_for_external_auto_unbind_process(object(), "event-owned-timeout", timeout=1, interval=1)


def test_external_wait_ignores_non_terminal_status_until_success(monkeypatch: pytest.MonkeyPatch) -> None:
    statuses = iter(["NEW", "PROCESSING", "SUCCESS"])
    sleeps: list[int] = []
    monotonic_values = iter([0.0, 0.0, 1.0, 2.0])

    def fake_get_process(_core_db_session: object, event_id: str) -> dict[str, Any]:
        return {"source_event_id": event_id, "status": next(statuses)}

    monkeypatch.setattr(uc24, "_get_external_auto_unbind_process", fake_get_process)
    monkeypatch.setattr(uc24.time, "monotonic", lambda: next(monotonic_values))
    monkeypatch.setattr(uc24.time, "sleep", sleeps.append)

    process = uc24._wait_for_external_auto_unbind_process(
        object(),
        "event-owned-terminal",
        timeout=3,
        interval=1,
        expected_statuses=("SUCCESS",),
    )

    assert process["status"] == "SUCCESS"
    assert sleeps == [1, 1]


def test_force_wait_ignores_existing_and_non_terminal_processes(monkeypatch: pytest.MonkeyPatch) -> None:
    snapshots = iter(
        [
            [{"id": 10, "status": "SUCCESS"}, {"id": 11, "status": "PROCESSING"}],
            [{"id": 10, "status": "SUCCESS"}, {"id": 11, "status": "SUCCESS"}],
        ],
    )
    sleeps: list[int] = []
    monotonic_values = iter([0.0, 0.0, 1.0])

    monkeypatch.setattr(uc24, "_check_auto_unbind_process", lambda *_args: next(snapshots))
    monkeypatch.setattr(uc24.time, "monotonic", lambda: next(monotonic_values))
    monkeypatch.setattr(uc24.time, "sleep", sleeps.append)

    process = uc24._wait_for_new_auto_unbind_process(
        object(),
        "inn-owned-force",
        existing_process_ids={10},
        timeout=2,
        interval=1,
        expected_statuses=("SUCCESS",),
    )

    assert process == {"id": 11, "status": "SUCCESS"}
    assert sleeps == [1]


class _RecordingSession:
    def __init__(self) -> None:
        self.executions: list[tuple[str, dict[str, Any]]] = []
        self.commits = 0

    def __enter__(self) -> _RecordingSession:
        return self

    def __exit__(self, *_exc_info: object) -> None:
        return None

    def execute(self, query: Any, params: dict[str, Any]) -> None:
        self.executions.append((str(query), params))

    def commit(self) -> None:
        self.commits += 1


class _RecordingDb:
    def __init__(self) -> None:
        self.session_obj = _RecordingSession()

    def session(self) -> _RecordingSession:
        return self.session_obj


def test_external_event_cleanup_deletes_exact_created_event_id() -> None:
    db = _RecordingDb()

    uc24._delete_external_unbind_auto_event(db, "event-owned-cleanup")

    assert db.session_obj.commits == 1
    assert db.session_obj.executions
    assert all(params == {"event_id": "event-owned-cleanup"} for _, params in db.session_obj.executions)
    assert any("WHERE source_event_id = :event_id" in query for query, _ in db.session_obj.executions)
    assert any("WHERE id = :event_id" in query for query, _ in db.session_obj.executions)


class _FetchOneResult:
    def __init__(self, row: tuple[Any, ...] | None) -> None:
        self.row = row

    def fetchone(self) -> tuple[Any, ...] | None:
        return self.row


class _ProfileRestoreSession:
    def __init__(self) -> None:
        self.executions: list[tuple[str, dict[str, Any]]] = []
        self.commits = 0
        self.updated_date = datetime(2026, 1, 1, tzinfo=UTC)
        self.bind_partner_date = datetime(2025, 12, 1, tzinfo=UTC)
        self.bind_partner_last_attempt_at = datetime(2025, 12, 2, tzinfo=UTC)

    def __enter__(self) -> _ProfileRestoreSession:
        return self

    def __exit__(self, *_exc_info: object) -> None:
        return None

    def execute(self, query: Any, params: dict[str, Any]) -> _FetchOneResult:
        query_text = str(query)
        self.executions.append((query_text, params))
        if "SELECT bind_partner_status" in query_text and "bind_partner_attempts" in query_text:
            return _FetchOneResult(
                (
                    "BIND",
                    "AUSN_CLIENT",
                    self.bind_partner_date,
                    2,
                    self.bind_partner_last_attempt_at,
                    self.updated_date,
                )
            )
        return _FetchOneResult(None)

    def commit(self) -> None:
        self.commits += 1


class _ProfileRestoreDb:
    def __init__(self) -> None:
        self.session_obj = _ProfileRestoreSession()

    def session(self) -> _ProfileRestoreSession:
        return self.session_obj


def _fail_external_wait_with_cleanup(db: _ProfileRestoreDb) -> None:
    with uc24.restored_profiles_state(db, "inn-owned-1"):
        try:
            uc24._wait_for_external_auto_unbind_process(
                db,
                "event-owned-timeout",
                timeout=1,
                interval=1,
                expected_statuses=("SUCCESS",),
            )
        finally:
            uc24._delete_external_unbind_auto_event(db, "event-owned-timeout")


def test_external_cleanup_and_profile_restore_run_when_wait_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    db = _ProfileRestoreDb()
    monotonic_values = iter([0.0, 0.0, 2.0])

    monkeypatch.setattr(uc24.time, "monotonic", lambda: next(monotonic_values))
    monkeypatch.setattr(uc24.time, "sleep", lambda _interval: None)

    with pytest.raises(pytest.fail.Exception, match="event-owned-timeout"):
        _fail_external_wait_with_cleanup(db)

    assert any("DELETE FROM auto_unbind_processes" in query for query, _ in db.session_obj.executions)
    assert any("DELETE FROM unbind_auto_events" in query for query, _ in db.session_obj.executions)
    assert any("UPDATE profiles" in query for query, _ in db.session_obj.executions)
    assert db.session_obj.executions[-1][1] == {
        "inn": "inn-owned-1",
        "bind_partner_status": "BIND",
        "registration_status": "AUSN_CLIENT",
        "bind_partner_date": db.session_obj.bind_partner_date,
        "bind_partner_attempts": 2,
        "bind_partner_last_attempt_at": db.session_obj.bind_partner_last_attempt_at,
        "updated_date": db.session_obj.updated_date,
    }
