"""
Global pytest fixtures for AUSN QA tests.

Provides:
- HTTP client fixtures
- Database session fixtures
- Authentication fixtures
- Test data generators
- Allure report configuration
"""

import os
import sys
from pathlib import Path

# Load .env file BEFORE importing settings
from dotenv import load_dotenv

from tests.env_discovery import discover_env_file


project_root = Path(__file__).parent.parent
env_file = discover_env_file(project_root)
if env_file is not None:
    load_dotenv(str(env_file), override=True)
    print(f"Loaded .env from {env_file}")

import httpx
import pytest
from loguru import logger
from pytest import FixtureRequest

from src.clients.api import HttpClient
from src.clients.database import DatabaseSession
from src.config.settings import Settings
from src.config.settings import settings
from src.steps.data_prep import DataPrepSteps
from src.utils.admin_auth import AdminAuthConfigurationError
from src.utils.admin_auth import AdminAuthError
from src.utils.admin_auth import get_admin_bearer_token


# =============================================================================
# CONFIGURATION FIXTURES
# =============================================================================


def _safe_console_log(message: object) -> None:
    """Print loguru messages without crashing on legacy Windows console encodings."""
    text = str(message)
    encoding = sys.stdout.encoding or "utf-8"
    safe_text = text.encode(encoding, errors="replace").decode(encoding)
    print(safe_text, end="")


@pytest.fixture(scope="session")
def config() -> Settings:
    """
    Get application settings.

    Returns:
        Settings instance with loaded configuration.
    """
    return settings


@pytest.fixture(scope="session", autouse=True)
def setup_logging() -> None:
    """
    Configure logging for test session.

    Automatically applied to all tests.
    """
    logger.remove()
    logger.add(
        _safe_console_log,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level=settings.log_level,
    )
    logger.info("Logging configured")


# =============================================================================
# HTTP CLIENT FIXTURES
# =============================================================================


@pytest.fixture
def http_client() -> HttpClient:
    """
    Create HTTP client for API requests.

    Returns:
        HttpClient instance.

    Example:
        >>> def test_api(http_client):
        ...     response = http_client.get("/api/v1/operations")
        ...     assert response.status_code == 200
    """
    client = HttpClient()
    yield client
    client.close()


@pytest.fixture
def tooling_http_client() -> HttpClient:
    """Create an HTTP client for the separately exposed tooling controller."""
    client = HttpClient(base_url=settings.tooling_url)
    yield client
    client.close()


@pytest.fixture
def http_client_with_auth(http_client: HttpClient, auth_headers: dict[str, str]) -> HttpClient:
    """
    Create HTTP client with authentication headers.

    Args:
        http_client: Base HTTP client fixture.
        auth_headers: Authentication headers fixture.

    Returns:
        HttpClient instance with auth headers.
    """
    # Headers are passed separately to allow override
    return http_client


# =============================================================================
# AUTHENTICATION FIXTURES
# =============================================================================


@pytest.fixture
def auth_token_ip() -> str:
    """
    Get authentication token for Individual Entrepreneur (IP).

    Returns:
        Auth token string.
    """
    return settings.auth_token_ip


@pytest.fixture
def auth_token_ul() -> str:
    """
    Get authentication token for Legal Entity (UL).

    Returns:
        Auth token string.
    """
    return settings.auth_token_ul


@pytest.fixture
def auth_token_unregistered_ip() -> str:
    """
    Get authentication token for unregistered Individual Entrepreneur.

    Used for UC-0, UC-2, UC-3, UC-4 (pre-registration flows).

    Returns:
        Auth token string.
    """
    return settings.auth_token_unregistered_ip


@pytest.fixture
def auth_token_registered_ip() -> str:
    """
    Get authentication token for registered Individual Entrepreneur.

    Used for UC-20 Tax Regime Change and other registered user flows.

    Returns:
        Auth token string.
    """
    # По умолчанию используем токен IP (зарегистрированный)
    return settings.auth_token_ip


@pytest.fixture
def auth_token_registered_ul() -> str:
    """
    Get authentication token for registered Legal Entity.

    Used for UC-20 Tax Regime Change and other registered user flows.

    Returns:
        Auth token string.
    """
    return settings.auth_token_ul


@pytest.fixture
def auth_token_bound_bank_client() -> str:
    """
    Get authentication token for BOUND_BANK_CLIENT role.

    BOUND_BANK_CLIENT: пользователь был в АУСН, привязан к банку,
    но больше не применяет АУСН. Имеет ограниченный доступ к операциям,
    сотрудникам, отчётам НДФЛ.

    Returns:
        Auth token string.
    """
    return settings.auth_token_bound_bank_client


@pytest.fixture
def auth_token_ex_bank_client() -> str:
    """
    Get authentication token for EX_BANK_CLIENT role.

    EX_BANK_CLIENT: пользователь был клиентом банка, но отвязался.
    Имеет ограниченный доступ только к просмотру исторических данных.

    Returns:
        Auth token string.
    """
    return settings.auth_token_ex_bank_client


@pytest.fixture(scope="session")
def admin_auth_token() -> str:
    """Get a fresh admin-backend Bearer token via dynamic authentication."""
    try:
        return get_admin_bearer_token(settings, post=httpx.post, require_dynamic=True)
    except AdminAuthConfigurationError as exc:
        pytest.fail(str(exc))
    except AdminAuthError as exc:
        pytest.fail(str(exc))


@pytest.fixture
def admin_auth_headers(admin_auth_token: str) -> dict[str, str]:
    """Auth headers for admin-backend requests."""
    return {"Authorization": admin_auth_token}


@pytest.fixture
def inn_bound_bank_client() -> str:
    """
    Get INN for BOUND_BANK_CLIENT test user.

    Returns:
        INN string.
    """
    return settings.inn_bound_bank_client


@pytest.fixture
def inn_ex_bank_client() -> str:
    """
    Get INN for EX_BANK_CLIENT test user.

    Returns:
        INN string.
    """
    return settings.inn_ex_bank_client


@pytest.fixture
def inn_registered_ul() -> str:
    """
    Get INN for registered Legal Entity.

    Returns:
        INN string.
    """
    return settings.inn_ul


@pytest.fixture
def auth_headers(auth_token_ip: str) -> dict[str, str]:
    """
    Get authentication headers for API requests.

    Args:
        auth_token_ip: IP auth token fixture.

    Returns:
        Dictionary with Authorization header.

    Example:
        >>> def test_authenticated_request(auth_headers):
        ...     response = requests.get(url, headers=auth_headers)
    """
    return {
        "Authorization": auth_token_ip,
        "X-Client-Data": auth_token_ip,
    }


@pytest.fixture
def auth_headers_ul(auth_token_ul: str) -> dict[str, str]:
    """
    Get authentication headers for UL requests.

    Args:
        auth_token_ul: UL auth token fixture.

    Returns:
        Dictionary with Authorization header.
    """
    return {
        "Authorization": auth_token_ul,
        "X-Client-Data": f"Bearer {auth_token_ul}",
    }


@pytest.fixture
def bound_bank_headers(auth_token_bound_bank_client: str) -> dict[str, str]:
    """
    Get authentication headers for BOUND_BANK_CLIENT requests.

    BOUND_BANK_CLIENT has access to: employees, PIT reports, notifications,
    possibility check, registration, cancellation.

    Args:
        auth_token_bound_bank_client: BOUND_BANK_CLIENT auth token fixture.

    Returns:
        Dictionary with Authorization header.
    """
    return {
        "Authorization": auth_token_bound_bank_client,
        "X-Client-Data": auth_token_bound_bank_client,
    }


@pytest.fixture
def ex_bank_headers(auth_token_ex_bank_client: str) -> dict[str, str]:
    """
    Get authentication headers for EX_BANK_CLIENT requests.

    EX_BANK_CLIENT has access to: employees, PIT reports, notifications,
    possibility check, registration (NO cancellation).

    Args:
        auth_token_ex_bank_client: EX_BANK_CLIENT auth token fixture.

    Returns:
        Dictionary with Authorization header.
    """
    return {
        "Authorization": auth_token_ex_bank_client,
        "X-Client-Data": auth_token_ex_bank_client,
    }


@pytest.fixture
def tooling_headers(auth_token_ip: str) -> dict[str, str]:
    """
    Get authentication headers for Tooling Controller requests.

    Tooling endpoints require Authorization header with IP token.

    Args:
        auth_token_ip: IP auth token fixture.

    Returns:
        Dictionary with Authorization header.
    """
    return {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Authorization": auth_token_ip,
    }


# =============================================================================
# DATABASE FIXTURES
# =============================================================================


@pytest.fixture
def db_session() -> DatabaseSession:
    """
    Create database session.

    Returns:
        DatabaseSession instance.

    Example:
        >>> def test_database_query(db_session):
        ...     with db_session.session() as session:
        ...         result = session.execute(text("SELECT 1"))
        ...         assert result.scalar() == 1
    """
    db = DatabaseSession()
    yield db
    db.close()


@pytest.fixture
def categorizer_db_session() -> DatabaseSession:
    """
    Create database session for categorizer database.

    Returns:
        DatabaseSession instance for categorizer DB.
    """
    from src.clients.database import CategorizerSession

    db = CategorizerSession()
    yield db
    db.close()


@pytest.fixture
def front_db_session() -> DatabaseSession:
    """
    Create database session for front-module database.

    Returns:
        DatabaseSession instance for front-module DB.
    """
    from src.clients.database import FrontModuleSession

    db = FrontModuleSession()
    yield db
    db.close()


@pytest.fixture
def core_db_session() -> DatabaseSession:
    """
    Create database session for ausn-core database.

    Returns:
        DatabaseSession instance for ausn-core DB.
    """
    from src.clients.database import AusnCoreSession

    db = AusnCoreSession()
    yield db
    db.close()


@pytest.fixture
def dbo_integration_db_session() -> DatabaseSession:
    """
    Create database session for dbo-integration database.

    Returns:
        DatabaseSession instance for dbo-integration DB.
    """
    from src.clients.database import DboIntegrationSession

    db = DboIntegrationSession()
    yield db
    db.close()


# =============================================================================
# TEST DATA FIXTURES
# =============================================================================


@pytest.fixture
def inn_ip() -> str:
    """
    Get INN for Individual Entrepreneur.

    Returns:
        INN string.
    """
    return settings.inn_ip


@pytest.fixture
def inn_ul() -> str:
    """
    Get INN for Legal Entity.

    Returns:
        INN string.
    """
    return settings.inn_ul


@pytest.fixture
def inn_unregistered_ip() -> str:
    """
    Get INN for unregistered Individual Entrepreneur.

    Returns:
        INN string.
    """
    return settings.inn_unregistered_ip


@pytest.fixture
def inn_registered_ip() -> str:
    """
    Get INN for registered Individual Entrepreneur (with application in processing).

    Returns:
        INN string.
    """
    return settings.inn_registered_ip


@pytest.fixture
def kpp_ul() -> str:
    """
    Get KPP for Legal Entity.

    Returns:
        KPP string.
    """
    return settings.kpp_ul


@pytest.fixture
def default_date_range() -> tuple[str, str]:
    """
    Get default date range for tests.

    Returns:
        Tuple of (begin_date, end_date).
    """
    return settings.default_begin_date, settings.default_end_date


@pytest.fixture
def begin_date(default_date_range: tuple[str, str]) -> str:
    """Get begin date from default range."""
    return default_date_range[0]


@pytest.fixture
def end_date(default_date_range: tuple[str, str]) -> str:
    """Get end date from default range."""
    return default_date_range[1]


# =============================================================================
# ALLURE FIXTURES
# =============================================================================


@pytest.fixture(scope="session", autouse=True)
def allure_setup() -> None:
    """
    Configure Allure report for test session.

    Automatically applied to all tests.
    """
    import allure_commons._allure as allure

    # Set test suite name
    allure_label = allure.label("suite", "AUSN QA Tests")
    logger.debug(f"Allure suite configured: {allure_label}")


# =============================================================================
# MARKER FIXTURES
# =============================================================================


@pytest.fixture
def smoke_marker(request: FixtureRequest) -> bool:
    """
    Check if test is marked as smoke test.

    Args:
        request: Pytest request object.

    Returns:
        True if test has smoke marker.
    """
    return request.node.get_closest_marker("smoke") is not None


@pytest.fixture
def regression_marker(request: FixtureRequest) -> bool:
    """
    Check if test is marked as regression test.

    Args:
        request: Pytest request object.

    Returns:
        True if test has regression marker.
    """
    return request.node.get_closest_marker("regression") is not None


# =============================================================================
# STEPS FIXTURES
# =============================================================================


@pytest.fixture
def data_prep(http_client: HttpClient, db_session: DatabaseSession | None = None) -> DataPrepSteps:
    """
    Create data preparation steps for test scenarios.

    Equivalent to Postman Pre-request Scripts.

    Args:
        http_client: HTTP client fixture.
        db_session: Optional database session fixture.

    Returns:
        DataPrepSteps instance.

    Example:
        >>> def test_example(data_prep):
        ...     begin_date, end_date = data_prep.generate_date_range()
        ...     operation_data = data_prep.generate_operation_data()
    """
    return DataPrepSteps(http_client, db_session)
