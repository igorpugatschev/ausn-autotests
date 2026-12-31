"""Regression tests for runtime client safety and configuration behavior."""

from __future__ import annotations

import importlib
import io
from collections import UserDict
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from loguru import logger

from src.clients import api
from src.clients.api import HttpClient
from src.clients.database import DatabaseSession
from src.config.settings import Settings


def _fake_sensitive_value(label: str) -> str:
    return f"synthetic-{label}-value"


class FakeSession:
    def __init__(self) -> None:
        self.closed = False
        self.rolled_back = False

    def close(self) -> None:
        self.closed = True

    def rollback(self) -> None:
        self.rolled_back = True


def test_http_client_respects_explicit_verify_ssl() -> None:
    assert HttpClient(verify_ssl=True).verify_ssl is True
    assert HttpClient(verify_ssl=False).verify_ssl is False


def test_settings_verify_tls_by_default() -> None:
    assert Settings.model_fields["skip_ssl_verify"].default is False


def test_settings_use_dedicated_tooling_endpoint_by_default() -> None:
    assert Settings.model_fields["tooling_url"].default == "http://127.0.0.1:8080"


def test_registered_and_unregistered_ip_defaults_are_distinct() -> None:
    assert Settings.model_fields["inn_registered_ip"].default == "900000000031"
    assert Settings.model_fields["inn_registered_ip"].default != Settings.model_fields["inn_unregistered_ip"].default


def test_settings_allow_explicit_tls_verification_override(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SKIP_SSL_VERIFY", "true")

    runtime_settings = Settings(_env_file=None)

    assert runtime_settings.skip_ssl_verify is True


def test_http_client_verifies_tls_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(api.settings, "skip_ssl_verify", False)

    assert HttpClient().verify_ssl is True


def test_http_client_passes_tls_verification_to_httpx(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[dict] = []

    def fake_client(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(headers={})

    monkeypatch.setattr(api.httpx, "Client", fake_client)

    HttpClient(verify_ssl=True)._get_client()

    assert calls[0]["verify"] is True


def test_http_client_propagates_explicit_skip_ssl_verify(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[dict] = []

    def fake_client(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(headers={})

    monkeypatch.setattr(api.settings, "skip_ssl_verify", True)
    monkeypatch.setattr(api.httpx, "Client", fake_client)

    HttpClient()._get_client()

    assert calls[0]["verify"] is False


def test_http_client_masks_sensitive_headers() -> None:
    headers = {
        "Authorization": "Bearer token",
        "X-Client-Data": "Bearer token",
        "Accept": "application/json",
    }

    assert HttpClient._safe_headers(headers) == {
        "Authorization": "***",
        "X-Client-Data": "***",
        "Accept": "application/json",
    }


def test_sanitize_payload_masks_nested_sensitive_values() -> None:
    payload = {
        "login": "test-user",
        "Password": "password-value",
        "nested": [
            {"accessToken": "token-value"},
            ({"client_secret": "secret-value"}, "unchanged"),
        ],
        "AuthorizationMetadata": "authorization-value",
        "X-Client-Data": "client-data-value",
    }

    assert api.sanitize_payload(payload) == {
        "login": "test-user",
        "Password": "***",
        "nested": [
            {"accessToken": "***"},
            ({"client_secret": "***"}, "unchanged"),
        ],
        "AuthorizationMetadata": "***",
        "X-Client-Data": "***",
    }


def test_sanitize_payload_preserves_non_sensitive_values_and_container_shape() -> None:
    payload = {
        "operation": {"id": 42, "active": True},
        "items": ["one", ("two", None)],
    }

    sanitized = api.sanitize_payload(payload)

    assert sanitized == payload
    assert isinstance(sanitized["items"], list)
    assert isinstance(sanitized["items"][1], tuple)


def test_sanitize_payload_masks_mapping_and_query_pair_sequences() -> None:
    payload = {
        "mapping": UserDict({"refresh_token": "mapping-secret", "page": 1}),
        "params": [("access_token", "query-secret"), ("page", 2)],
    }

    sanitized = api.sanitize_payload(payload)

    assert sanitized["mapping"] == {"refresh_token": "***", "page": 1}
    assert sanitized["params"] == [("access_token", "***"), ("page", 2)]


def test_safe_url_removes_userinfo_query_and_fragment() -> None:
    safe_url = api._safe_url("https://user:password@example.test/path?access_token=query#fragment-secret")

    assert safe_url == "https://example.test/path"


def test_request_logging_does_not_expose_sensitive_values_or_response_body() -> None:
    request_secret = _fake_sensitive_value("request-secret")
    token_secret = _fake_sensitive_value("token-secret")
    url_secret = _fake_sensitive_value("url-secret")
    response_personal_data = "personal-response-value"
    output = io.StringIO()
    sink_id = logger.add(output, level="DEBUG", format="{message}")
    transport = httpx.MockTransport(
        lambda request: httpx.Response(
            200,
            json={"fullName": response_personal_data},
            request=request,
        ),
    )
    client = HttpClient(base_url="https://example.test")
    client._client = httpx.Client(base_url=client.base_url, transport=transport)

    try:
        client.post(
            f"/resource?access_token={url_secret}",
            headers={"Authorization": f"Bearer {token_secret}"},
            params={"page": 1},
            json={"password": request_secret, "visible": "diagnostic-value"},
        )
    finally:
        client.close()
        logger.remove(sink_id)

    logs = output.getvalue()
    assert request_secret not in logs
    assert token_secret not in logs
    assert url_secret not in logs
    assert response_personal_data not in logs
    assert "diagnostic-value" in logs
    assert "status_code" in logs
    assert "response_bytes" in logs


@pytest.mark.parametrize(
    ("module_name", "function_name", "args"),
    [
        ("postman.runners.run_single_collection", "run_single_collection", ("collection",)),
        ("postman.runners.run_all_kafka_tests", "run_all_kafka_tests", ()),
    ],
)
def test_newman_runners_do_not_disable_tls_verification(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    module_name: str,
    function_name: str,
    args: tuple[str, ...],
) -> None:
    runner = importlib.import_module(module_name)
    commands: list[list[str]] = []

    def fake_run(command: list[str], **_kwargs: Any) -> SimpleNamespace:
        commands.append(command)
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(runner.subprocess, "run", fake_run)
    if hasattr(runner, "find_collection"):
        collection = tmp_path / "collection.postman_collection.json"
        collection.write_text("{}", encoding="utf-8")
        monkeypatch.setattr(runner, "find_collection", lambda *_args: collection)

    assert getattr(runner, function_name)(*args) is True
    assert commands
    assert all("--insecure" not in command for command in commands)


def test_http_client_close_is_idempotent() -> None:
    client = HttpClient()

    client.close()
    client.close()

    assert client._client is None


def test_database_context_manager_closes_session(monkeypatch: pytest.MonkeyPatch) -> None:
    db = DatabaseSession()
    fake_session = FakeSession()
    monkeypatch.setattr(db, "session", lambda: fake_session)

    with db:
        assert fake_session.closed is False

    assert fake_session.closed is True
    assert fake_session.rolled_back is False


def test_database_context_manager_rolls_back_on_exception(monkeypatch: pytest.MonkeyPatch) -> None:
    db = DatabaseSession()
    fake_session = FakeSession()
    monkeypatch.setattr(db, "session", lambda: fake_session)

    with pytest.raises(RuntimeError, match="boom"), db:
        raise RuntimeError("boom")

    assert fake_session.closed is True
    assert fake_session.rolled_back is True


def test_default_auth_token_does_not_fallback_to_fake_token() -> None:
    settings = Settings(auth_token_ip="")

    assert settings.auth_token == ""
