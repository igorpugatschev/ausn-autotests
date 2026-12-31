"""Helpers for obtaining admin-backend Bearer tokens."""

from collections.abc import Callable
from typing import Any
from typing import Protocol
from typing import cast

import httpx


class AdminAuthError(RuntimeError):
    """Base error for admin authentication failures."""


class AdminAuthConfigurationError(AdminAuthError):
    """Raised when admin authentication settings are incomplete."""


class AdminAuthSettings(Protocol):
    """Settings required for admin authentication."""

    admin_auth_token: str
    admin_auth_url: str
    admin_auth_client_id: str
    admin_auth_client_secret: str
    admin_auth_username: str
    admin_auth_password: str
    admin_auth_provider: str
    http_timeout: float


class AdminAuthResponse(Protocol):
    """HTTP response shape used by admin authentication."""

    status_code: int
    text: str

    def json(self) -> dict[str, Any]:
        """Return response JSON body."""


AdminAuthPost = Callable[..., AdminAuthResponse]


def get_admin_bearer_token(
    settings: AdminAuthSettings,
    post: AdminAuthPost | None = None,
    *,
    require_dynamic: bool = False,
) -> str:
    """Get an admin-backend Bearer token from dynamic auth or a static fallback."""
    auth_post = post or cast(AdminAuthPost, httpx.post)

    if _uses_admin_login(settings):
        _require_settings(
            {
                "admin_auth_url": settings.admin_auth_url,
                "admin_auth_username": settings.admin_auth_username,
                "admin_auth_password": settings.admin_auth_password,
            }
        )
        return _fetch_admin_login_token(settings, auth_post)

    if _has_password_grant_settings(settings):
        return _fetch_password_grant_token(settings, auth_post)

    if _has_any_password_grant_setting(settings):
        _require_settings(
            {
                "admin_auth_url": settings.admin_auth_url,
                "admin_auth_client_id": settings.admin_auth_client_id,
                "admin_auth_client_secret": settings.admin_auth_client_secret,
                "admin_auth_username": settings.admin_auth_username,
                "admin_auth_password": settings.admin_auth_password,
            }
        )

    if require_dynamic:
        raise AdminAuthConfigurationError(
            "Dynamic admin auth is required: configure ADMIN_AUTH_URL, "
            "ADMIN_AUTH_USERNAME and ADMIN_AUTH_PASSWORD for /auth/login"
        )

    if settings.admin_auth_token:
        return _normalize_bearer_token(settings.admin_auth_token)

    raise AdminAuthConfigurationError(
        "Admin auth is not configured: set dynamic admin auth settings or ADMIN_AUTH_TOKEN"
    )


def _uses_admin_login(settings: AdminAuthSettings) -> bool:
    return bool(settings.admin_auth_provider or settings.admin_auth_url.rstrip("/").endswith("/auth/login"))


def _has_password_grant_settings(settings: AdminAuthSettings) -> bool:
    return all(
        [
            settings.admin_auth_url,
            settings.admin_auth_client_id,
            settings.admin_auth_client_secret,
            settings.admin_auth_username,
            settings.admin_auth_password,
        ]
    )


def _has_any_password_grant_setting(settings: AdminAuthSettings) -> bool:
    return any(
        [
            settings.admin_auth_url,
            settings.admin_auth_client_id,
            settings.admin_auth_client_secret,
            settings.admin_auth_username,
            settings.admin_auth_password,
        ]
    )


def _require_settings(values: dict[str, str]) -> None:
    missing = [name for name, value in values.items() if not value]
    if missing:
        raise AdminAuthConfigurationError(f"Admin auth is not configured: set {', '.join(missing)}")


def _fetch_admin_login_token(settings: AdminAuthSettings, post: AdminAuthPost) -> str:
    payload = {
        "login": settings.admin_auth_username,
        "password": settings.admin_auth_password,
    }
    if settings.admin_auth_provider:
        payload["provider"] = settings.admin_auth_provider

    response = _post_admin_auth(
        post,
        settings.admin_auth_url,
        json=payload,
        headers={"Content-Type": "application/json"},
        timeout=settings.http_timeout,
    )
    access_token = response.json().get("accessToken") or response.json().get("access_token")
    if not access_token:
        raise AdminAuthError("Admin auth response does not contain accessToken")

    return _normalize_bearer_token(str(access_token))


def _fetch_password_grant_token(settings: AdminAuthSettings, post: AdminAuthPost) -> str:
    response = _post_admin_auth(
        post,
        settings.admin_auth_url,
        data={
            "grant_type": "password",
            "client_id": settings.admin_auth_client_id,
            "client_secret": settings.admin_auth_client_secret,
            "username": settings.admin_auth_username,
            "password": settings.admin_auth_password,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=settings.http_timeout,
    )
    access_token = response.json().get("access_token")
    if not access_token:
        raise AdminAuthError("Admin auth response does not contain access_token")

    return _normalize_bearer_token(str(access_token))


def _post_admin_auth(post: AdminAuthPost, url: str, **kwargs: object) -> AdminAuthResponse:
    try:
        response = post(url, **kwargs)
    except httpx.HTTPError as exc:
        raise AdminAuthError(f"Admin auth request failed: {exc}") from exc

    if response.status_code != 200:
        raise AdminAuthError(f"Admin auth failed: {response.status_code} {response.text}")

    return response


def _normalize_bearer_token(token: str) -> str:
    stripped = token.strip()
    return stripped if stripped.lower().startswith("bearer ") else f"Bearer {stripped}"
