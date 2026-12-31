"""Regression tests for the Graylog dashboard CLI."""

from __future__ import annotations

import importlib
import sys
import types
from types import SimpleNamespace
from typing import Any

import pytest


class FakeGraylogDashboardCreator:
    def __init__(self, base_url: str, username: str, password: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.password = password

    def load_config(self, config_path: str) -> dict[str, object]:
        assert config_path == "docs/graylog_dashboard_config.json"
        return {
            "dashboard": {
                "title": "AUSN QA Dashboard",
                "description": "Smoke dashboard",
                "stream_id": "stream-1",
                "widgets": [],
                "saved_searches": [],
            },
        }

    def test_connection(self) -> bool:
        raise AssertionError("test_connection() should not be called when --skip-test is used")

    def create_dashboard(self, config: dict[str, Any]) -> str:
        assert config["dashboard"]["title"] == "AUSN QA Dashboard"
        return "view-123"

    def create_saved_searches(self, config: dict[str, Any]) -> list[str]:
        assert config["dashboard"]["stream_id"] == "stream-1"
        return ["search-1"]


def load_graylog_dashboard_module(monkeypatch: pytest.MonkeyPatch):
    fake_requests: Any = types.ModuleType("requests")
    fake_requests.Session = object
    fake_requests.exceptions = SimpleNamespace(
        ConnectionError=ConnectionError,
        Timeout=TimeoutError,
        RequestException=Exception,
    )
    monkeypatch.setitem(sys.modules, "requests", fake_requests)
    sys.modules.pop("scripts.create_graylog_dashboard", None)
    return importlib.import_module("scripts.create_graylog_dashboard")


def test_main_prints_dashboard_url_from_creator_base_url_without_args_url(
    monkeypatch: pytest.MonkeyPatch,
    capsys,
) -> None:
    graylog_dashboard = load_graylog_dashboard_module(monkeypatch)
    monkeypatch.setenv("GRAYLOG_URL", "http://graylog.example:9000")
    monkeypatch.setenv("GRAYLOG_USERNAME", "demo-user")
    monkeypatch.setenv("GRAYLOG_PASSWORD", "demo-password")
    monkeypatch.setattr(graylog_dashboard, "GraylogDashboardCreator", FakeGraylogDashboardCreator)
    monkeypatch.setattr(sys, "argv", ["create_graylog_dashboard.py", "--skip-test"])

    graylog_dashboard.main()

    captured = capsys.readouterr()
    assert "URL: http://graylog.example:9000/dashboards/view-123" in captured.out
    assert "Saved searches: 1" in captured.out
