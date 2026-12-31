"""
API/DB regression tests for PKAUSN-1750.

Functional area: taxpayers_on_dbo + taxpayer_registry driven profile refresh.

Source of truth:
    - Jira PKAUSN-1750
    - ausn-core TaxpayersOnDboService.runTaxpayersOnDboTask
    - ausn-core TaxpayerRegistryRepository.findTaxpayersOnDboWithUpdateFlag

Rule: every test owns test data. If matching data does not exist, the test creates it.
"""

from __future__ import annotations

import random
from datetime import date
from datetime import timedelta
from typing import Any

import allure
import pytest
from sqlalchemy import text

from src.clients.database import DatabaseSession


TEST_INN_PREFIX = "9901750"


def _fetch_one(
    core_db_session: DatabaseSession,
    query: str,
    params: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Return one row as mapping."""
    with core_db_session.session() as session:
        row = session.execute(text(query), params or {}).mappings().first()
    return dict(row) if row else None


def _execute(
    core_db_session: DatabaseSession,
    query: str,
    params: dict[str, Any] | None = None,
) -> None:
    """Execute mutation SQL and commit."""
    with core_db_session.session() as session:
        session.execute(text(query), params or {})
        session.commit()


def _new_test_inn() -> str:
    """Generate valid 12-digit INN dedicated to PKAUSN-1750 test data."""
    return f"{TEST_INN_PREFIX}{random.randint(10000, 99999)}"


def _cleanup_test_inn(core_db_session: DatabaseSession, inn: str) -> None:
    """Remove only test-owned data."""
    _execute(
        core_db_session,
        """
        DELETE FROM taxpayers_on_dbo WHERE inn = :inn;
        DELETE FROM taxpayer_registry WHERE inn = :inn;
        DELETE FROM profiles WHERE inn = :inn;
        """,
        {"inn": inn},
    )


def _cleanup_test_data(core_db_session: DatabaseSession) -> None:
    """Remove all PKAUSN-1750 test-owned rows."""
    _execute(
        core_db_session,
        """
        DELETE FROM taxpayers_on_dbo WHERE inn LIKE :inn_prefix;
        DELETE FROM taxpayer_registry WHERE inn LIKE :inn_prefix;
        DELETE FROM profiles WHERE inn LIKE :inn_prefix;
        """,
        {"inn_prefix": f"{TEST_INN_PREFIX}%"},
    )


@pytest.fixture(autouse=True)
def cleanup_pkausn_1750_test_data(core_db_session: DatabaseSession):
    """Keep test-created PKAUSN-1750 data isolated between runs."""
    _cleanup_test_data(core_db_session)
    yield
    _cleanup_test_data(core_db_session)


def _insert_profile_refresh_data(
    core_db_session: DatabaseSession,
    *,
    inn: str,
    profile_status: str,
    registry_status: str = "SENT",
    in_taxpayers_on_dbo: bool = True,
    actual_start_date: date | None = None,
    actual_end_date: date | None = None,
    expected_registration_date: date | None = None,
    expected_unregistration_date: date | None = None,
) -> None:
    """Create complete data set for taxpayer profile refresh checks."""
    _cleanup_test_inn(core_db_session, inn)

    period = {
        "actualStartDate": (actual_start_date or date.today()).isoformat(),
        "actualEndDate": actual_end_date.isoformat() if actual_end_date else None,
    }
    period_json = (
        f"""[{{"actualStartDate": "{period["actualStartDate"]}", """
        f""""actualEndDate": {f'"{period["actualEndDate"]}"' if period["actualEndDate"] else "null"}}}]"""
    )

    _execute(
        core_db_session,
        """
        INSERT INTO profiles(
            inn,
            permission,
            registration_status,
            expected_registration_date,
            expected_unregistration_date,
            created_date,
            updated_date
        )
        VALUES (
            :inn,
            'TAXES',
            :profile_status,
            :expected_registration_date,
            :expected_unregistration_date,
            NOW(),
            NOW()
        );

        INSERT INTO taxpayer_registry(
            inn,
            raw_periods,
            periods,
            status,
            created_date,
            updated_date
        )
        VALUES (
            :inn,
            :raw_periods,
            CAST(:periods AS jsonb),
            :registry_status,
            NOW(),
            NOW()
        );
        """,
        {
            "inn": inn,
            "profile_status": profile_status,
            "expected_registration_date": expected_registration_date,
            "expected_unregistration_date": expected_unregistration_date,
            "raw_periods": period["actualStartDate"],
            "periods": period_json,
            "registry_status": registry_status,
        },
    )

    if in_taxpayers_on_dbo:
        _execute(
            core_db_session,
            """
            INSERT INTO taxpayers_on_dbo(inn, created_date, updated_date)
            VALUES (:inn, NOW(), NOW());
            """,
            {"inn": inn},
        )


def _find_returning_client_candidate(core_db_session: DatabaseSession) -> dict[str, Any] | None:
    """
    Find existing returning-client data.

    A candidate is present in taxpayer_registry and taxpayers_on_dbo, has an active AUSN period,
    but profile is not AUSN_CLIENT.
    """
    return _fetch_one(
        core_db_session,
        """
        SELECT tr.inn
        FROM taxpayer_registry tr
        JOIN taxpayers_on_dbo tod ON tod.inn = tr.inn
        JOIN profiles p ON p.inn = tr.inn
        WHERE p.registration_status != 'AUSN_CLIENT'
          AND EXISTS (
              SELECT 1
              FROM jsonb_array_elements(tr.periods) AS period
              WHERE (period->>'actualStartDate')::date <= CURRENT_DATE
                AND (
                    period->>'actualEndDate' IS NULL
                    OR (period->>'actualEndDate')::date >= CURRENT_DATE
                )
          )
        LIMIT 1;
        """,
    )


def _ensure_returning_client_data(core_db_session: DatabaseSession) -> str:
    """Find returning-client data or create it."""
    existing = _find_returning_client_candidate(core_db_session)
    if existing:
        return str(existing["inn"])

    inn = _new_test_inn()
    _insert_profile_refresh_data(
        core_db_session,
        inn=inn,
        profile_status="IS_NOT_AUSN_CLIENT",
        registry_status="SENT",
        in_taxpayers_on_dbo=True,
        actual_start_date=date.today() - timedelta(days=1),
        actual_end_date=None,
    )
    return inn


def _find_taxpayer_update_flag(core_db_session: DatabaseSession, inn: str) -> dict[str, Any] | None:
    """
    Execute SQL equivalent to TaxpayerRegistryRepository.findTaxpayersOnDboWithUpdateFlag.
    """
    return _fetch_one(
        core_db_session,
        """
        SELECT
            tr.inn,
            CASE
                WHEN tr.status = 'NOT_SENT' THEN true

                WHEN p.expected_registration_date IS NOT NULL
                    AND p.expected_registration_date <= CURRENT_DATE
                    AND p.registration_status != 'AUSN_CLIENT' THEN true

                WHEN p.expected_unregistration_date IS NOT NULL
                    AND p.expected_unregistration_date <= CURRENT_DATE
                    AND p.registration_status != 'IS_NOT_AUSN_CLIENT' THEN true

                WHEN p.registration_status != 'AUSN_CLIENT'
                    AND EXISTS (
                        SELECT 1
                        FROM jsonb_array_elements(tr.periods) AS period
                        WHERE (period->>'actualStartDate')::date <= CURRENT_DATE
                          AND (
                              period->>'actualEndDate' IS NULL
                              OR (period->>'actualEndDate')::date >= CURRENT_DATE
                          )
                    ) THEN true

                ELSE false
            END AS needs_update
        FROM taxpayer_registry tr
        INNER JOIN taxpayers_on_dbo tod ON tod.inn = tr.inn
        LEFT JOIN profiles p ON p.inn = tr.inn
        WHERE tr.inn = :inn;
        """,
        {"inn": inn},
    )


@allure.feature("Core — taxpayers_on_dbo profile refresh")
@allure.story("PKAUSN-1750 - obnovlenie profiles cherez taxpayer_registry i taxpayers_on_dbo")
@pytest.mark.integration
@pytest.mark.pkausn_1750
class TestTaxpayersOnDboProfileRefresh:
    """Regression coverage for PKAUSN-1750 data selection rules."""

    @allure.title("TC-1750-01: vozvraschayuschiysya klient s tekuschim periodom popadaet v obnovlenie profilya")
    def test_returning_client_with_current_period_needs_profile_update(
        self,
        core_db_session: DatabaseSession,
    ) -> None:
        """If no matching data exists, create it and verify needs_update=true."""
        inn = _ensure_returning_client_data(core_db_session)

        row = _find_taxpayer_update_flag(core_db_session, inn)

        assert row is not None, "Клиент должен быть в пересечении taxpayer_registry и taxpayers_on_dbo"
        assert row["needs_update"] is True

    @allure.title("TC-1750-02: klient vne taxpayers_on_dbo ne popadaet v obnovlenie profilya")
    def test_client_without_taxpayers_on_dbo_is_not_selected(
        self,
        core_db_session: DatabaseSession,
    ) -> None:
        """The same active registry period must not be processed without taxpayers_on_dbo row."""
        inn = _new_test_inn()
        _insert_profile_refresh_data(
            core_db_session,
            inn=inn,
            profile_status="IS_NOT_AUSN_CLIENT",
            registry_status="SENT",
            in_taxpayers_on_dbo=False,
            actual_start_date=date.today() - timedelta(days=1),
            actual_end_date=None,
        )

        row = _find_taxpayer_update_flag(core_db_session, inn)

        assert row is None

    @allure.title("TC-1750-03: korrektnyy AUSN_CLIENT s tekuschim periodom ne trebuet obnovleniya")
    def test_current_ausn_client_does_not_need_profile_update(
        self,
        core_db_session: DatabaseSession,
    ) -> None:
        """Already correct profile status should stay out of updatedTaxpayers."""
        inn = _new_test_inn()
        _insert_profile_refresh_data(
            core_db_session,
            inn=inn,
            profile_status="AUSN_CLIENT",
            registry_status="SENT",
            in_taxpayers_on_dbo=True,
            actual_start_date=date.today() - timedelta(days=1),
            actual_end_date=None,
        )

        row = _find_taxpayer_update_flag(core_db_session, inn)

        assert row is not None, "Клиент должен входить в allTaxpayers для отчёта"
        assert row["needs_update"] is False

    @allure.title("TC-1750-04: NOT_SENT v peresechenii registry/on_dbo trebuet obrabotki")
    def test_not_sent_registry_in_intersection_needs_update(
        self,
        core_db_session: DatabaseSession,
    ) -> None:
        """NOT_SENT registry row must still be selected after PKAUSN-1750 optimization."""
        inn = _new_test_inn()
        _insert_profile_refresh_data(
            core_db_session,
            inn=inn,
            profile_status="AUSN_CLIENT",
            registry_status="NOT_SENT",
            in_taxpayers_on_dbo=True,
            actual_start_date=date.today() - timedelta(days=1),
            actual_end_date=None,
        )

        row = _find_taxpayer_update_flag(core_db_session, inn)

        assert row is not None
        assert row["needs_update"] is True
