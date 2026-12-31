"""
HTTP Client for REST API testing.

Based on httpx library with async support, automatic retries,
and comprehensive logging.
"""

from collections.abc import Mapping
from collections.abc import Sequence
from typing import Any
from typing import Self

import httpx
from loguru import logger

from src.config.settings import settings


SENSITIVE_KEY_CONCEPTS = (
    "authorization",
    "password",
    "secret",
    "token",
    "x-client-data",
)


def _rebuild_collection(original: Any, sanitized: Any) -> Any:
    """Rebuild a common collection type, falling back to the sanitized value."""
    if isinstance(original, list):
        return list(sanitized)
    if isinstance(original, tuple):
        return tuple(sanitized)
    try:
        return type(original)(sanitized)
    except TypeError:
        return sanitized


def sanitize_payload(value: Any) -> Any:
    """Recursively mask credential-like dictionary values."""
    if isinstance(value, Mapping):
        sanitized = {
            key: "***"
            if any(concept in str(key).lower() for concept in SENSITIVE_KEY_CONCEPTS)
            else sanitize_payload(item)
            for key, item in value.items()
        }
        return _rebuild_collection(value, sanitized)
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        items = list(value)
        is_pair_sequence = bool(items) and all(
            isinstance(item, Sequence)
            and not isinstance(item, (str, bytes, bytearray))
            and len(item) == 2
            and isinstance(item[0], str)
            for item in items
        )
        if is_pair_sequence:
            sanitized_items = [
                _rebuild_collection(
                    item,
                    [
                        item[0],
                        "***"
                        if any(concept in item[0].lower() for concept in SENSITIVE_KEY_CONCEPTS)
                        else sanitize_payload(item[1]),
                    ],
                )
                for item in items
            ]
        else:
            sanitized_items = [sanitize_payload(item) for item in items]
        return _rebuild_collection(value, sanitized_items)
    return value


def _safe_url(value: str) -> str:
    """Remove credentials and non-routing URL components before logging."""
    try:
        return str(
            httpx.URL(value).copy_with(
                username=None,
                password=None,
                query=None,
                fragment=None,
            )
        )
    except httpx.InvalidURL:
        return "<invalid-url>"


def _data_metadata(value: Any) -> dict[str, Any] | None:
    """Describe a non-JSON body without logging its content."""
    if value is None:
        return None
    length = len(value) if hasattr(value, "__len__") else None
    return {"type": type(value).__name__, "length": length}


class HttpClient:
    """
    HTTP client for making API requests.

    Features:
    - Base URL configuration
    - Automatic authentication headers
    - Request/response logging
    - Timeout management
    - SSL verification toggle

    Example:
        >>> client = HttpClient(base_url="http://localhost:8000")
        >>> response = client.get(
        ...     "/api/v1/operations", headers={"Authorization": "Bearer token"}
        ... )
        >>> print(response.status_code)
        200
    """

    def __init__(
        self,
        base_url: str | None = None,
        timeout: float | None = None,
        verify_ssl: bool | None = None,
    ) -> None:
        """
        Initialize HTTP client.

        Args:
            base_url: Base URL for API requests. Defaults to settings.base_url.
            timeout: Request timeout in seconds. Defaults to settings.http_timeout.
            verify_ssl: Enable SSL verification. Defaults to the inverse of settings.skip_ssl_verify.
        """
        self.base_url = base_url or settings.base_url
        self.timeout = timeout or settings.http_timeout
        self.verify_ssl = verify_ssl if verify_ssl is not None else not settings.skip_ssl_verify

        self._client: httpx.Client | None = None

        logger.debug(
            f"HttpClient initialized: base_url={_safe_url(self.base_url)}, "
            f"timeout={self.timeout}s, verify_ssl={self.verify_ssl}",
        )

    def __enter__(self) -> Self:
        """Context manager entry."""
        self._client = httpx.Client(
            base_url=self.base_url,
            timeout=httpx.Timeout(self.timeout),
            verify=self.verify_ssl,
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
        )
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Context manager exit."""
        if self._client:
            self._client.close()

    def _get_client(self) -> httpx.Client:
        """Get or create httpx client."""
        if self._client is None:
            self._client = httpx.Client(
                base_url=self.base_url,
                timeout=httpx.Timeout(self.timeout),
                verify=self.verify_ssl,
                headers={
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                },
            )
        return self._client

    @staticmethod
    def _safe_headers(headers: dict[str, str]) -> dict[str, str]:
        """Mask headers that may contain authentication tokens."""
        return sanitize_payload(headers)

    def request(
        self,
        method: str,
        url: str,
        headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        data: Any | None = None,
        **kwargs: Any,
    ) -> httpx.Response:
        """
        Make HTTP request.

        Args:
            method: HTTP method (GET, POST, PUT, DELETE, PATCH).
            url: Request URL (appended to base_url).
            headers: Optional headers to merge with defaults.
            params: Optional query parameters.
            json: Optional JSON body (will be serialized).
            data: Optional form data or raw data.
            **kwargs: Additional arguments passed to httpx.

        Returns:
            httpx.Response object.

        Raises:
            httpx.HTTPError: On request failure.
        """
        client = self._get_client()
        merged_headers = {**client.headers, **(headers or {})}
        safe_url = _safe_url(url)

        logger.info(f"{method} {safe_url}")
        request_payload = {
            "headers": merged_headers,
            "params": params,
            "json": json,
            "data": _data_metadata(data),
        }
        logger.debug("Request payload: {}", sanitize_payload(request_payload))

        response = client.request(
            method=method,
            url=url,
            headers=merged_headers,
            params=params,
            json=json,
            data=data,
            **kwargs,
        )

        logger.info(f"{method} {safe_url} → {response.status_code}")
        logger.debug(
            "Response metadata: {}",
            {
                "status_code": response.status_code,
                "response_bytes": len(response.content),
                "content_type": response.headers.get("content-type"),
            },
        )

        return response

    def get(self, url: str, **kwargs: Any) -> httpx.Response:
        """Make GET request."""
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs: Any) -> httpx.Response:
        """Make POST request."""
        return self.request("POST", url, **kwargs)

    def put(self, url: str, **kwargs: Any) -> httpx.Response:
        """Make PUT request."""
        return self.request("PUT", url, **kwargs)

    def delete(self, url: str, **kwargs: Any) -> httpx.Response:
        """Make DELETE request."""
        return self.request("DELETE", url, **kwargs)

    def patch(self, url: str, **kwargs: Any) -> httpx.Response:
        """Make PATCH request."""
        return self.request("PATCH", url, **kwargs)

    def close(self) -> None:
        """Close the underlying HTTP client."""
        if self._client:
            self._client.close()
            self._client = None
