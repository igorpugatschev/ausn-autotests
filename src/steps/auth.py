"""
Authentication steps for test scenarios.

Provides reusable authentication actions.
"""

from loguru import logger

from src.clients.api import HttpClient


class AuthSteps:
    """
    Authentication steps for test scenarios.

    Example:
        >>> auth = AuthSteps(client)
        >>> token = auth.login_with_token("token_string")
    """

    def __init__(self, client: HttpClient) -> None:
        """
        Initialize auth steps.

        Args:
            client: HTTP client for API requests.
        """
        self.client = client
        logger.debug("AuthSteps initialized")

    def login_with_token(self, token: str) -> dict[str, str]:
        """
        Get authentication headers with token.

        Args:
            token: Authentication token.

        Returns:
            Dictionary with auth headers.
        """
        logger.info("Logging in with token")

        return {
            "Authorization": token,
            "X-Client-Data": f"Bearer {token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    def validate_token(self, token: str) -> bool:
        """
        Validate authentication token.

        Args:
            token: Token to validate.

        Returns:
            True if token is valid.
        """
        logger.debug("Validating token")

        headers = self.login_with_token(token)

        try:
            response = self.client.get("/api/v1/taxpayer", headers=headers)
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Token validation failed: {e}")
            return False
