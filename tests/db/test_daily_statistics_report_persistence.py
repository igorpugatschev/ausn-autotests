"""Read-only schema/invariant checks plus an opt-in daily-statistics email E2E."""

from __future__ import annotations

import os
from datetime import date
from typing import Any

import allure
import pytest
from sqlalchemy import text

from src.clients.api import HttpClient
from src.clients.database import DatabaseSession


EXPECTED_COLUMNS = {
    "id": ("uuid", "NO"),
    "report_type": ("character varying", "NO"),
    "report_date": ("date", "NO"),
    "status": ("character varying", "NO"),
    "content": ("jsonb", "NO"),
    "recipients": ("text", "NO"),
    "sent_at": ("timestamp with time zone", "YES"),
    "error_message": ("text", "YES"),
    "retry_attempts": ("integer", "NO"),
    "created_at": ("timestamp with time zone", "NO"),
    "updated_at": ("timestamp with time zone", "NO"),
}


def _fetch_mappings(core_db_session: DatabaseSession, query: str) -> list[dict[str, Any]]:
    with core_db_session.session() as session:
        return [dict(row) for row in session.execute(text(query)).mappings()]


@allure.feature("Daily statistics report persistence")
@allure.story("Database migration contract")
@pytest.mark.integration
class TestDailyStatisticsReportPersistence:
    """Validate read-only schema/invariants; the email E2E is separately opt-in."""

    def test_schema_matches_daily_statistics_report_migration(self, core_db_session: DatabaseSession) -> None:
        columns = _fetch_mappings(
            core_db_session,
            """
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_schema = 'public'
              AND table_name = 'daily_statistics_report'
            ORDER BY ordinal_position
            """,
        )
        actual_columns = {row["column_name"]: (row["data_type"], row["is_nullable"]) for row in columns}
        assert actual_columns == EXPECTED_COLUMNS

        indexes = _fetch_mappings(
            core_db_session,
            """
            SELECT indexname, indexdef
            FROM pg_indexes
            WHERE schemaname = 'public'
              AND tablename = 'daily_statistics_report'
              AND indexname = 'uniq_daily_statistics_report__type_date'
            """,
        )
        assert len(indexes) == 1
        assert "UNIQUE INDEX" in indexes[0]["indexdef"]
        assert "(report_type, report_date)" in indexes[0]["indexdef"]

    def test_existing_rows_satisfy_persistence_invariants(self, core_db_session: DatabaseSession) -> None:
        violations = _fetch_mappings(
            core_db_session,
            """
            SELECT id
            FROM daily_statistics_report
            WHERE report_type NOT IN (
                    'AUSN_CLIENTS', 'FAILED_OPERATIONS', 'FAILED_REGISTRATIONS', 'FAILED_PIT_REPORTS'
                )
               OR status NOT IN ('CREATED', 'SENT', 'FAILED')
               OR retry_attempts < 0
               OR (status = 'SENT' AND sent_at IS NULL)
            LIMIT 1
            """,
        )
        assert violations == []

    @allure.story("Automatic daily generation")
    @pytest.mark.skipif(
        os.getenv("RUN_DAILY_STATISTICS_SCHEDULE_TEST") != "1",
        reason=("Requires the test environment after the scheduled 08:00 Asia/Barnaul run"),
    )
    def test_scheduled_generation_creates_all_report_types_for_current_date(
        self,
        core_db_session: DatabaseSession,
    ) -> None:
        """Проверить, что cron в 01:00 UTC создал четыре отчёта за сегодня."""
        reports = _fetch_mappings(
            core_db_session,
            """
            SELECT
                report_type,
                status,
                (created_at AT TIME ZONE 'UTC')::time AS created_utc_time
            FROM daily_statistics_report
            WHERE report_date = CURRENT_DATE
            ORDER BY report_type
            """,
        )

        assert {row["report_type"] for row in reports} == {
            "AUSN_CLIENTS",
            "FAILED_OPERATIONS",
            "FAILED_REGISTRATIONS",
            "FAILED_PIT_REPORTS",
        }, reports
        assert len(reports) == 4
        assert all(row["status"] in {"CREATED", "SENT", "FAILED"} for row in reports), reports
        assert all(row["created_utc_time"].hour == 1 for row in reports), reports

    @allure.story("Manual generation and email delivery")
    @pytest.mark.skipif(
        os.getenv("RUN_DAILY_STATISTICS_EMAIL_TEST") != "1",
        reason=("Requires explicit daily-statistics email approval: set RUN_DAILY_STATISTICS_EMAIL_TEST=1"),
    )
    def test_force_generation_persists_and_sends_all_report_types(
        self,
        tooling_http_client: HttpClient,
        tooling_headers: dict[str, str],
        core_db_session: DatabaseSession,
    ) -> None:
        """Run only after explicit approval because this sends a real email."""
        response = tooling_http_client.post(
            "/v1/tooling/force-daily-statistics-report",
            headers=tooling_headers,
        )
        assert response.status_code == 200, response.text

        reports = _fetch_mappings(
            core_db_session,
            """
            SELECT report_type, status, sent_at, error_message, retry_attempts
            FROM daily_statistics_report
            WHERE report_date = CURRENT_DATE
            ORDER BY report_type
            """,
        )
        assert {row["report_type"] for row in reports} == {
            "AUSN_CLIENTS",
            "FAILED_OPERATIONS",
            "FAILED_REGISTRATIONS",
            "FAILED_PIT_REPORTS",
        }
        assert len(reports) == 4
        assert all(row["status"] == "SENT" for row in reports), reports
        assert all(row["sent_at"] is not None for row in reports)
        assert all(row["error_message"] is None for row in reports)
        assert all(row["retry_attempts"] >= 0 for row in reports)
        assert date.today().isoformat() == reports[0]["sent_at"].date().isoformat()
