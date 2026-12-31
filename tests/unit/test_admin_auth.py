"""Unit tests for admin authentication token utility."""

from types import SimpleNamespace

from src.utils.admin_auth import get_admin_bearer_token


def _fake_credential(label: str) -> str:
    return f"synthetic-{label}-value"


class _FakeJsonResponse:
    def __init__(self, payload: dict[str, str], status_code: int = 200, text: str = "OK") -> None:
        self._payload = payload
        self.status_code = status_code
        self.text = text

    def json(self) -> dict[str, str]:
        return self._payload


def test_get_admin_bearer_token_prefers_login_endpoint_over_static_token() -> None:
    """Fresh admin login should win over a stale ADMIN_AUTH_TOKEN value."""
    stale_token = _fake_credential("stale-token")
    fresh_token = _fake_credential("fresh-token")
    password = _fake_credential("password")
    settings = SimpleNamespace(
        admin_auth_token=f"Bearer {stale_token}",
        admin_auth_url="http://admin.test/api/v1/admin/auth/login",
        admin_auth_client_id="",
        admin_auth_client_secret="",
        admin_auth_username="ausn-test-user",
        admin_auth_password=password,
        admin_auth_provider="KEYCLOAK",
        http_timeout=30.0,
    )
    captured: dict[str, object] = {}

    def fake_post(*args: object, **kwargs: object) -> _FakeJsonResponse:
        captured["args"] = args
        captured["kwargs"] = kwargs
        return _FakeJsonResponse({"accessToken": fresh_token})

    token = get_admin_bearer_token(settings, post=fake_post)

    assert token == f"Bearer {fresh_token}"
    assert captured["args"] == ("http://admin.test/api/v1/admin/auth/login",)
    assert captured["kwargs"] == {
        "json": {
            "login": "ausn-test-user",
            "password": password,
            "provider": "KEYCLOAK",
        },
        "headers": {"Content-Type": "application/json"},
        "timeout": 30.0,
    }


def test_get_admin_bearer_token_falls_back_to_static_token() -> None:
    """Static token remains supported when no dynamic admin auth is configured."""
    static_token = _fake_credential("static-token")
    settings = SimpleNamespace(
        admin_auth_token=static_token,
        admin_auth_url="",
        admin_auth_client_id="",
        admin_auth_client_secret="",
        admin_auth_username="",
        admin_auth_password="",
        admin_auth_provider="",
        http_timeout=30.0,
    )

    token = get_admin_bearer_token(settings)

    assert token == f"Bearer {static_token}"
