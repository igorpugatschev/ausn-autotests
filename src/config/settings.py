"""
Application settings and configuration.

Uses pydantic-settings for environment-based configuration
with automatic validation and type checking.
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict


class DatabaseSettings(BaseSettings):
    """Database connection settings."""

    name: str = Field(default="front_module", description="Database name")
    host: str = Field(default="127.0.0.1", description="Database host")
    port: int = Field(default=5432, description="Database port")
    user: str = Field(default="postgres", description="Database user")
    password: str = Field(default="", description="Database password")

    @property
    def url(self) -> str:
        """Get database connection URL."""
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.name}"


class KafkaSettings(BaseSettings):
    """Kafka connection settings."""

    bootstrap_servers: str = Field(
        default="127.0.0.1:9092",
        description="Kafka bootstrap servers",
    )
    consumer_group: str = Field(
        default="ausn-qa-tests",
        description="Default consumer group",
    )

    # Topics
    topic_operation_in: str = Field(
        default="operation-categorizer.operation-in",
        description="Operation input topic",
    )
    topic_manual_in: str = Field(
        default="operation-categorizer.manual-in",
        description="Manual operation input topic",
    )
    topic_operation_out: str = Field(
        default="operation-categorizer.operation-out",
        description="Operation output topic",
    )


class Settings(BaseSettings):
    """
    Main application settings.

    Loads configuration from environment variables with fallback
    to default values. All settings can be overridden via .env file
    or environment variables.

    Example:
        >>> from src.config import settings
        >>> print(settings.BASE_URL)
        http://127.0.0.1:8001/ausn-service
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # =========================================================================
    # API ENDPOINTS
    # =========================================================================

    base_url: str = Field(
        default="http://127.0.0.1:8001/ausn-service",
        description="Base URL for Core Service",
    )
    front_url: str = Field(
        default="http://127.0.0.1:8081/ausn-service",
        description="Front Module URL (DBO)",
    )
    possibility_url: str = Field(
        default="http://127.0.0.1:8001/ausn-service",
        description="Possibility Check Service URL",
    )
    tooling_url: str = Field(
        default="http://127.0.0.1:8080",
        description="Tooling Controller URL",
    )
    skb_url: str = Field(
        default="http://127.0.0.1:8082",
        description="SKB-bank Front Module URL",
    )

    # =========================================================================
    # KAFKA / REDPANDA
    # =========================================================================

    redpanda_url: str = Field(
        default="http://127.0.0.1:8090",
        description="Redpanda Console UI URL",
    )
    kafka_bootstrap_servers: str = Field(
        default="127.0.0.1:9092",
        description="Kafka bootstrap servers",
    )
    kafka_consume_timeout: float = Field(
        default=10.0,
        description="Kafka consume timeout in seconds",
    )

    # =========================================================================
    # DATABASE
    # =========================================================================

    db_host: str = Field(default="127.0.0.1", description="Database host")
    db_port: int = Field(default=5432, description="Database port")

    db_name_categorizer: str = Field(
        default="categorizer",
        description="Categorizer database name",
    )
    db_name_front: str = Field(
        default="front_module",
        description="Front-module database name",
    )
    db_name_core: str = Field(
        default="ausn_core",
        description="AUSN-core database name",
    )
    db_name_dbo_integration: str = Field(
        default="dbo-integration",
        description="DBO integration database name",
    )

    db_user: str = Field(default="postgres", description="Database user")
    db_password: str = Field(default="", description="Database password")

    db_pool_size: int = Field(default=10, description="Database connection pool size")
    db_max_overflow: int = Field(default=20, description="Database max overflow connections")

    # =========================================================================
    # AUTHENTICATION
    # =========================================================================

    auth_token_ip: str = Field(
        default="",
        description="Authentication token for IP (Individual Entrepreneur)",
    )
    auth_token_ul: str = Field(
        default="",
        description="Authentication token for UL (Legal Entity)",
    )
    auth_token_unregistered_ip: str = Field(
        default="",
        description="Authentication token for unregistered IP",
    )
    auth_token_bound_bank_client: str = Field(
        default="",
        description="Authentication token for BOUND_BANK_CLIENT role (was in AUSN, has account)",
    )
    auth_token_ex_bank_client: str = Field(
        default="",
        description="Authentication token for EX_BANK_CLIENT role (was client, left AUSN)",
    )
    admin_auth_token: str = Field(
        default="",
        description="Authentication token for admin-backend (Keycloak Bearer token)",
    )
    admin_auth_url: str = Field(
        default="",
        description="Admin Keycloak token endpoint URL",
    )
    admin_auth_client_id: str = Field(
        default="",
        description="Admin Keycloak client ID",
    )
    admin_auth_client_secret: str = Field(
        default="",
        description="Admin Keycloak client secret",
    )
    admin_auth_username: str = Field(
        default="",
        description="Admin Keycloak username",
    )
    admin_auth_password: str = Field(
        default="",
        description="Admin Keycloak password",
    )
    admin_auth_provider: str = Field(
        default="",
        description="Admin-backend auth provider for /auth/login",
    )
    inn_ip: str = Field(default="900000000031", description="INN for IP")
    inn_ul: str = Field(default="9000000027", description="INN for UL")
    inn_unregistered_ip: str = Field(default="900000000008", description="INN for unregistered IP")
    inn_registered_ip: str = Field(default="900000000031", description="INN for registered IP")
    inn_bound_bank_client: str = Field(
        default="3333333333",
        description="INN for BOUND_BANK_CLIENT test user",
    )
    inn_ex_bank_client: str = Field(
        default="4444444444",
        description="INN for EX_BANK_CLIENT test user",
    )
    kpp_ul: str = Field(default="770000007", description="KPP for UL")

    # =========================================================================
    # TEST CONFIGURATION
    # =========================================================================

    default_begin_date: str = Field(
        default="2025-01-01",
        description="Default begin date for tests",
    )
    default_end_date: str = Field(
        default="2025-12-31",
        description="Default end date for tests",
    )

    http_timeout: float = Field(default=30.0, description="HTTP request timeout in seconds")
    max_retries: int = Field(default=3, description="Maximum retry attempts")
    retry_delay: float = Field(default=1.0, description="Delay between retries in seconds")

    # =========================================================================
    # LOGGING
    # =========================================================================

    log_level: str = Field(default="INFO", description="Logging level")
    log_file: str = Field(default="logs/ausn_qa.log", description="Log file path")

    # =========================================================================
    # ALLURE REPORT
    # =========================================================================

    allure_results_dir: str = Field(
        default=".reports/allure-results",
        description="Allure results directory",
    )
    allure_report_dir: str = Field(
        default=".reports/allure-report",
        description="Allure report directory",
    )

    # =========================================================================
    # ENVIRONMENT
    # =========================================================================

    environment: str = Field(default="local", description="Environment (local, ci, prod)")
    debug: bool = Field(default=False, description="Debug mode")
    skip_ssl_verify: bool = Field(
        default=False,
        description="Disable SSL verification only for an explicitly configured local stand",
    )

    # =========================================================================
    # HELPER PROPERTIES
    # =========================================================================

    @property
    def db_config(self) -> DatabaseSettings:
        """Get database configuration."""
        return DatabaseSettings(
            name=self.db_name_front,
            host=self.db_host,
            port=self.db_port,
            user=self.db_user,
            password=self.db_password,
        )

    @property
    def kafka_config(self) -> KafkaSettings:
        """Get Kafka configuration."""
        return KafkaSettings(
            bootstrap_servers=self.kafka_bootstrap_servers,
        )

    @property
    def auth_token(self) -> str:
        """Get default authentication token."""
        return self.auth_token_ip

    @property
    def inn(self) -> str:
        """Get default INN."""
        return self.inn_ip


@lru_cache
def get_settings() -> Settings:
    """
    Get cached settings instance.

    Returns:
        Settings instance with loaded configuration.

    Example:
        >>> settings = get_settings()
        >>> print(settings.base_url)
    """
    return Settings()


# Global settings instance
settings = get_settings()
