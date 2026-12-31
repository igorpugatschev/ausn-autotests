"""
Database client for PostgreSQL connections.

Based on SQLAlchemy 2.0 with session management.
"""

from typing import Any

from loguru import logger
from sqlalchemy import create_engine
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session
from sqlalchemy.orm import sessionmaker

from src.config.settings import DatabaseSettings
from src.config.settings import settings


class DatabaseSession:
    """
    Database session manager for PostgreSQL.

    Features:
    - Connection pooling
    - Automatic session management
    - Context manager support
    - Query execution helpers

    Example:
        >>> db = DatabaseSession()
        >>> with db.session() as session:
        ...     result = session.execute(text("SELECT 1"))
        ...     print(result.scalar())
        1
    """

    def __init__(
        self,
        database: str | None = None,
        host: str | None = None,
        port: int | None = None,
        user: str | None = None,
        password: str | None = None,
        pool_size: int | None = None,
    ) -> None:
        """
        Initialize database session.

        Args:
            database: Database name. Defaults to settings.db_name_front.
            host: Database host. Defaults to settings.db_host.
            port: Database port. Defaults to settings.db_port.
            user: Database user. Defaults to settings.db_user.
            password: Database password. Defaults to settings.db_password.
            pool_size: Connection pool size. Defaults to settings.db_pool_size.
        """
        self.config = DatabaseSettings(
            name=database or settings.db_name_front,
            host=host or settings.db_host,
            port=port or settings.db_port,
            user=user or settings.db_user,
            password=password or settings.db_password,
        )

        self.pool_size = pool_size or settings.db_pool_size
        self._engine: Engine | None = None
        self._session_factory: sessionmaker[Session] | None = None
        self._context_session: Session | None = None

        logger.debug(
            f"DatabaseSession initialized: "
            f"host={self.config.host}, database={self.config.name}, "
            f"pool_size={self.pool_size}",
        )

    @property
    def engine(self) -> Engine:
        """Get or create SQLAlchemy engine."""
        if self._engine is None:
            connection_url = (
                f"postgresql://{self.config.user}:{self.config.password}"
                f"@{self.config.host}:{self.config.port}/{self.config.name}"
            )

            self._engine = create_engine(
                connection_url,
                pool_size=self.pool_size,
                max_overflow=settings.db_max_overflow,
                pool_pre_ping=True,
                echo=settings.debug,
            )

            logger.info(f"Database engine created for {self.config.name}")

        return self._engine

    @property
    def session_factory(self) -> sessionmaker[Session]:
        """Get or create session factory."""
        if self._session_factory is None:
            self._session_factory = sessionmaker(
                bind=self.engine,
                autocommit=False,
                autoflush=False,
                expire_on_commit=False,
            )

        return self._session_factory

    def session(self) -> Session:
        """
        Create a new database session.

        Returns:
            SQLAlchemy Session object.

        Example:
            >>> db = DatabaseSession()
            >>> session = db.session()
            >>> try:
            ...     session.execute(text("SELECT 1"))
            ... finally:
            ...     session.close()
        """
        return self.session_factory()

    def __enter__(self) -> Session:
        """Context manager entry."""
        self._context_session = self.session()
        return self._context_session

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Context manager exit."""
        if self._context_session is not None:
            if exc_type is not None:
                self._context_session.rollback()
            self._context_session.close()
            self._context_session = None

    def execute(self, query: str, params: dict[str, Any] | None = None) -> Any:
        """
        Execute raw SQL query.

        Args:
            query: SQL query string.
            params: Optional query parameters.

        Returns:
            Query result.

        Example:
            >>> db = DatabaseSession()
            >>> result = db.execute(
            ...     "SELECT * FROM operations WHERE inn = :inn", {"inn": "900000000031"}
            ... )
            >>> for row in result:
            ...     print(row)
        """
        with self.session() as session:
            result = session.execute(text(query), params or {})
            session.commit()
            return result

    def get_one(self, query: str, params: dict[str, Any] | None = None) -> Any | None:
        """
        Execute query and return first result.

        Args:
            query: SQL query string.
            params: Optional query parameters.

        Returns:
            First row or None if no results.
        """
        with self.session() as session:
            result = session.execute(text(query), params or {})
            return result.first()

    def get_all(self, query: str, params: dict[str, Any] | None = None) -> list[Any]:
        """
        Execute query and return all results.

        Args:
            query: SQL query string.
            params: Optional query parameters.

        Returns:
            List of all rows.
        """
        with self.session() as session:
            result = session.execute(text(query), params or {})
            return list(result.all())

    def close(self) -> None:
        """Close the database engine and dispose connection pool."""
        if self._engine:
            self._engine.dispose()
            self._engine = None
            logger.info("Database engine closed")


# Pre-configured sessions for different databases
class CategorizerSession(DatabaseSession):
    """Database session for categorizer database."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(database=settings.db_name_categorizer, **kwargs)


class FrontModuleSession(DatabaseSession):
    """Database session for front-module database."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(database=settings.db_name_front, **kwargs)


class AusnCoreSession(DatabaseSession):
    """Database session for ausn-core database."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(database=settings.db_name_core, **kwargs)


class DboIntegrationSession(DatabaseSession):
    """Database session for dbo-integration database."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(database=settings.db_name_dbo_integration, **kwargs)
