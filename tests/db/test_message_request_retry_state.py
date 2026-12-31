r"""
Контрактные проверки БД для состояния повторных опросов message_requests по PKAUSN-775.

Источники контракта:
    - Jira PKAUSN-775: "Обработка 500 ошибок от ФНС".
    - GitLab ausn-core MR !590, влит в develop 2026-07-03.
    - Миграция C:\work\ausn\ausn-core 2026-06-30__add-message-requests-retry-state.xml.

Тест работает только на чтение: проверяет схему и метаданные Liquibase.
"""

from __future__ import annotations

from typing import Any

import allure
import pytest
from sqlalchemy import text

from src.clients.database import DatabaseSession


RETRY_MIGRATION = "database/migrations/2026/2026-06-30__add-message-requests-retry-state.xml"


def _fetch_mappings(
    core_db_session: DatabaseSession,
    query: str,
    params: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    with core_db_session.session() as session:
        return [dict(row) for row in session.execute(text(query), params or {}).mappings()]


@allure.feature("AUSN Core message_requests retry state")
@allure.story("Retry polling state after FNS transport errors")
@pytest.mark.integration
class TestMessageRequestRetryStateContract:
    """Контрактные проверки БД для состояния повторных опросов message_requests."""

    @allure.title("message_requests retry columns, index, and migration metadata")
    def test_message_requests_retry_state_schema_is_applied(self, core_db_session: DatabaseSession) -> None:
        """Источник: Jira PKAUSN-775, GitLab ausn-core MR !590, Liquibase-миграция состояния повторных опросов."""
        columns = _fetch_mappings(
            core_db_session,
            """
            SELECT column_name, data_type, is_nullable, column_default
            FROM information_schema.columns
            WHERE table_name = 'message_requests'
              AND column_name IN ('retry_attempts', 'next_retry_at', 'retry_deadline_at', 'status', 'response_body')
            ORDER BY column_name
            """,
        )
        columns_by_name = {row["column_name"]: row for row in columns}

        assert columns_by_name["retry_attempts"] == {
            "column_name": "retry_attempts",
            "data_type": "integer",
            "is_nullable": "NO",
            "column_default": "0",
        }
        assert columns_by_name["next_retry_at"]["data_type"] == "timestamp with time zone"
        assert columns_by_name["next_retry_at"]["is_nullable"] == "YES"
        assert columns_by_name["retry_deadline_at"]["data_type"] == "timestamp with time zone"
        assert columns_by_name["retry_deadline_at"]["is_nullable"] == "YES"
        assert columns_by_name["status"]["data_type"] == "character varying"
        assert columns_by_name["response_body"]["data_type"] == "jsonb"

        indexes = _fetch_mappings(
            core_db_session,
            """
            SELECT indexname, indexdef
            FROM pg_indexes
            WHERE tablename = 'message_requests'
              AND indexname = 'idx_message_requests_status_next_retry_at'
            """,
        )
        assert indexes == [
            {
                "indexname": "idx_message_requests_status_next_retry_at",
                "indexdef": (
                    "CREATE INDEX idx_message_requests_status_next_retry_at "
                    "ON public.message_requests USING btree (status, next_retry_at)"
                ),
            },
        ]

        changesets = _fetch_mappings(
            core_db_session,
            """
            SELECT id, filename
            FROM databasechangelog
            WHERE filename = :migration_filename
            ORDER BY orderexecuted
            """,
            {"migration_filename": RETRY_MIGRATION},
        )
        assert changesets == [
            {"id": "1", "filename": RETRY_MIGRATION},
            {"id": "2", "filename": RETRY_MIGRATION},
            {"id": "3", "filename": RETRY_MIGRATION},
            {"id": "4", "filename": RETRY_MIGRATION},
        ]
