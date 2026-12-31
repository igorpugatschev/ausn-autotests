"""Unit tests for admin authentication fixtures."""

from collections.abc import Callable
from typing import Any
from typing import cast

import pytest

import tests.conftest as global_fixtures


def _fake_credential(label: str) -> str:
    return f"synthetic-{label}-value"


class _FakeJsonResponse:
    def __init__(self, payload: dict[str, str], status_code: int = 200, text: str = "OK") -> None:
        self._payload = payload
        self.status_code = status_code
        self.text = text

    def json(self) -> dict[str, str]:
        return self._payload


def _call_admin_auth_token_fixture() -> str:
    fixture_body = cast(
        Callable[[], str],
        cast(Any, global_fixtures.admin_auth_token).__wrapped__,
    )
    return fixture_body()


def test_admin_auth_token_rejects_static_token_without_dynamic_login(monkeypatch: pytest.MonkeyPatch) -> None:
    """Admin API tests must not send requests with a potentially stale static token."""
    configured_token = _fake_credential("configured-token")
    monkeypatch.setattr(global_fixtures.settings, "admin_auth_token", configured_token)
    monkeypatch.setattr(global_fixtures.settings, "admin_auth_url", "")
    monkeypatch.setattr(global_fixtures.settings, "admin_auth_client_id", "")
    monkeypatch.setattr(global_fixtures.settings, "admin_auth_client_secret", "")
    monkeypatch.setattr(global_fixtures.settings, "admin_auth_username", "")
    monkeypatch.setattr(global_fixtures.settings, "admin_auth_password", "")
    monkeypatch.setattr(global_fixtures.settings, "admin_auth_provider", "")
    monkeypatch.setattr(
        global_fixtures.httpx,
        "post",
        lambda *args, **kwargs: pytest.fail("password grant should not be requested when admin_auth_token is set"),
    )

    with pytest.raises(pytest.fail.Exception, match="Dynamic admin auth is required"):
        _call_admin_auth_token_fixture()


def test_admin_auth_token_uses_admin_backend_login(monkeypatch: pytest.MonkeyPatch) -> None:
    """Admin-backend login endpoint should return a Bearer token for API tests."""
    captured: dict[str, object] = {}
    login_token = _fake_credential("login-token")
    password = _fake_credential("password")

    monkeypatch.setattr(global_fixtures.settings, "admin_auth_token", "")
    monkeypatch.setattr(global_fixtures.settings, "admin_auth_url", "http://admin.test/api/v1/admin/auth/login")
    monkeypatch.setattr(global_fixtures.settings, "admin_auth_client_id", "")
    monkeypatch.setattr(global_fixtures.settings, "admin_auth_client_secret", "")
    monkeypatch.setattr(global_fixtures.settings, "admin_auth_username", "ausn-test-user")
    monkeypatch.setattr(global_fixtures.settings, "admin_auth_password", password)
    monkeypatch.setattr(global_fixtures.settings, "admin_auth_provider", "KEYCLOAK")

    def fake_post(*args: object, **kwargs: object) -> _FakeJsonResponse:
        captured["args"] = args
        captured["kwargs"] = kwargs
        return _FakeJsonResponse({"accessToken": login_token})

    monkeypatch.setattr(global_fixtures.httpx, "post", fake_post)

    token = _call_admin_auth_token_fixture()

    assert token == f"Bearer {login_token}"
    assert captured["args"] == ("http://admin.test/api/v1/admin/auth/login",)
    assert captured["kwargs"] == {
        "json": {
            "login": "ausn-test-user",
            "password": password,
            "provider": "KEYCLOAK",
        },
        "headers": {"Content-Type": "application/json"},
        "timeout": global_fixtures.settings.http_timeout,
    }


def test_admin_auth_token_keeps_password_grant_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    """Legacy token endpoint configuration should keep using form password grant."""
    captured: dict[str, object] = {}
    grant_token = _fake_credential("grant-token")
    client_secret = _fake_credential("client-secret")
    password = _fake_credential("password")

    monkeypatch.setattr(global_fixtures.settings, "admin_auth_token", "")
    monkeypatch.setattr(global_fixtures.settings, "admin_auth_url", "http://keycloak.test/token")
    monkeypatch.setattr(global_fixtures.settings, "admin_auth_client_id", "admin-client")
    monkeypatch.setattr(global_fixtures.settings, "admin_auth_client_secret", client_secret)
    monkeypatch.setattr(global_fixtures.settings, "admin_auth_username", "admin-user")
    monkeypatch.setattr(global_fixtures.settings, "admin_auth_password", password)
    monkeypatch.setattr(global_fixtures.settings, "admin_auth_provider", "")

    def fake_post(*args: object, **kwargs: object) -> _FakeJsonResponse:
        captured["args"] = args
        captured["kwargs"] = kwargs
        return _FakeJsonResponse({"access_token": grant_token})

    monkeypatch.setattr(global_fixtures.httpx, "post", fake_post)

    token = _call_admin_auth_token_fixture()

    assert token == f"Bearer {grant_token}"
    assert captured["args"] == ("http://keycloak.test/token",)
    assert captured["kwargs"] == {
        "data": {
            "grant_type": "password",
            "client_id": "admin-client",
            "client_secret": client_secret,
            "username": "admin-user",
            "password": password,
        },
        "headers": {"Content-Type": "application/x-www-form-urlencoded"},
        "timeout": global_fixtures.settings.http_timeout,
    }
