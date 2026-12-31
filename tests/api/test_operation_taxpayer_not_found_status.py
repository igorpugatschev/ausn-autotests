"""Regression tests for TAXPAYER_NOT_FOUND operation status handling."""

import json
import uuid
from typing import Any

import allure
import pytest
from sqlalchemy import text

from src.clients.database import DatabaseSession


def _fetch_all(
    core_db_session: DatabaseSession,
    query: str,
    params: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    with core_db_session.session() as session:
        rows = session.execute(text(query), params or {}).mappings().all()
    return [dict(row) for row in rows]


def _execute(core_db_session: DatabaseSession, query: str, params: dict[str, Any] | None = None) -> None:
    with core_db_session.session() as session:
        session.execute(text(query), params or {})
        session.commit()


def _operation_data(operation_id: str, trace_id: str) -> str:
    return json.dumps(
        {
            "id": operation_id,
            "traceId": trace_id,
            "amount": 1000.00,
            "docNo": "qa-pkausn-1783",
            "payerInn": "9000000002",
            "payerAccount": "40702810745080005206",
            "payerName": "QA Payer",
            "payerBic": "049205805",
            "payerBank": "QA Bank",
            "recipientInn": "9876543210",
            "recipientAccount": "40702810745080005207",
            "recipient": "QA Recipient",
            "recipientBic": "049205805",
            "recipientBank": "QA Bank",
            "chargeDate": "2027-01-01T10:00:00Z",
            "currencyCode": "RUB",
            "uin": "0",
            "paymentPurpose": "PKAUSN-1783 TAXPAYER_NOT_FOUND regression",
            "accountNumber": "40702810745080005206",
            "operationType": "01",
            "categorySource": "ACCOUNTING",
            "specifics": [{"operationTaxBaseCode": 5, "amount": 1000.00}],
        },
        ensure_ascii=False,
    )


def _create_case(core_db_session: DatabaseSession) -> tuple[str, str, str]:
    suffix = uuid.uuid4().hex[:12]
    inn = f"790{uuid.uuid4().int % 1_000_000_000:09d}"
    in_period_operation_id = f"qa-pkausn-1783-in-{suffix}"
    out_period_operation_id = f"qa-pkausn-1783-out-{suffix}"
    refusal = json.dumps(
        [{"reasonCode": "TAXPAYER_NOT_FOUND", "reasonDescription": "Taxpayer not found"}],
        ensure_ascii=False,
    )
    error_reasons = json.dumps({"TAXPAYER_NOT_FOUND": "Taxpayer not found"}, ensure_ascii=False)

    _execute(
        core_db_session,
        """
        INSERT INTO taxpayer_registry(inn, raw_periods, periods, status, created_date, updated_date)
        VALUES (
            :inn,
            :raw_periods,
            CAST(:periods AS jsonb),
            'NOT_SENT',
            NOW(),
            NOW()
        );

        INSERT INTO operations (
            id, inn, data, effective_date, status, message_id, refusal_to_accept,
            error_reasons, is_to_reprocess, created_date, updated_date
        )
        VALUES
        (
            :in_period_operation_id,
            :inn,
            CAST(:in_period_data AS jsonb),
            DATE '2027-01-01',
            'AWAITING_REGISTRATION',
            NULL,
            CAST(:refusal AS jsonb),
            CAST(:error_reasons AS jsonb),
            false,
            NOW(),
            NOW()
        ),
        (
            :out_period_operation_id,
            :inn,
            CAST(:out_period_data AS jsonb),
            DATE '2026-12-31',
            'FAILED',
            NULL,
            CAST(:refusal AS jsonb),
            NULL,
            false,
            NOW(),
            NOW()
        );
        """,
        {
            "inn": inn,
            "raw_periods": "2027-01-01-2027-12-31",
            "periods": json.dumps([{"actualStartDate": "2027-01-01", "actualEndDate": "2027-12-31"}]),
            "in_period_operation_id": in_period_operation_id,
            "out_period_operation_id": out_period_operation_id,
            "in_period_data": _operation_data(in_period_operation_id, in_period_operation_id),
            "out_period_data": _operation_data(out_period_operation_id, out_period_operation_id),
            "refusal": refusal,
            "error_reasons": error_reasons,
        },
    )
    return inn, in_period_operation_id, out_period_operation_id


def _cleanup_case(core_db_session: DatabaseSession, inn: str, operation_ids: tuple[str, str]) -> None:
    _execute(
        core_db_session,
        """
        DELETE FROM operations_history WHERE operation_id IN (:operation_id_1, :operation_id_2);
        DELETE FROM operations_cancel WHERE document_id IN (:operation_id_1, :operation_id_2);
        DELETE FROM operations WHERE id IN (:operation_id_1, :operation_id_2);
        DELETE FROM taxpayer_registry WHERE inn = :inn;
        """,
        {"inn": inn, "operation_id_1": operation_ids[0], "operation_id_2": operation_ids[1]},
    )


@allure.feature("Core - Operation Status")
@allure.story("PKAUSN-1783 - TAXPAYER_NOT_FOUND keeps operation awaiting registration inside AUSN period")
@pytest.mark.integration
@pytest.mark.pkausn_1783
class TestOperationTaxpayerNotFoundStatus:
    @allure.title("TC-1783-01: effective_date inside AUSN period maps to AWAITING_REGISTRATION")
    def test_taxpayer_not_found_inside_ausn_period_awaits_registration(
        self,
        core_db_session: DatabaseSession,
    ) -> None:
        inn, in_period_operation_id, out_period_operation_id = _create_case(core_db_session)
        try:
            rows = _fetch_all(
                core_db_session,
                """
                SELECT
                    o.id,
                    o.status,
                    o.refusal_to_accept,
                    o.error_reasons,
                    EXISTS (
                        SELECT 1
                        FROM taxpayer_registry tr,
                             jsonb_array_elements(COALESCE(tr.periods, '[]'::jsonb)) AS period
                        WHERE tr.inn = o.inn
                          AND o.effective_date >= (period ->> 'actualStartDate')::date
                          AND (
                              period ->> 'actualEndDate' IS NULL
                              OR period ->> 'actualEndDate' = ''
                              OR o.effective_date <= (period ->> 'actualEndDate')::date
                          )
                    ) AS effective_date_in_ausn_period
                FROM operations o
                WHERE o.id IN (:in_period_operation_id, :out_period_operation_id)
                ORDER BY o.id
                """,
                {
                    "in_period_operation_id": in_period_operation_id,
                    "out_period_operation_id": out_period_operation_id,
                },
            )
            by_id = {row["id"]: row for row in rows}

            in_period = by_id[in_period_operation_id]
            assert in_period["effective_date_in_ausn_period"] is True
            assert in_period["status"] == "AWAITING_REGISTRATION"
            assert in_period["refusal_to_accept"][0]["reasonCode"] == "TAXPAYER_NOT_FOUND"
            assert in_period["error_reasons"]["TAXPAYER_NOT_FOUND"] == "Taxpayer not found"

            out_period = by_id[out_period_operation_id]
            assert out_period["effective_date_in_ausn_period"] is False
            assert out_period["status"] == "FAILED"
            assert out_period["refusal_to_accept"][0]["reasonCode"] == "TAXPAYER_NOT_FOUND"
        finally:
            _cleanup_case(core_db_session, inn, (in_period_operation_id, out_period_operation_id))
