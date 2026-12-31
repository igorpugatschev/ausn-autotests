from __future__ import annotations

import os
from pathlib import Path

import pytest


DBO_INTEGRATION_SOURCE = Path(os.getenv("AUSN_DBO_INTEGRATION_SOURCE", r"C:\work\ausn\ausn-dbo-integration"))
FRONT_GATEWAY_SOURCE = Path(os.getenv("AUSN_FRONT_GATEWAY_SOURCE", r"C:\work\ausn\ausn-front-gateway"))

DBO_APPLICATION = Path("src/main/resources/application.yml")
DBO_CLEANUP_JOB = Path(
    "src/main/kotlin/se/exampleorg/ausn/dbointegration/integrations/"
    "faktura/service/operations/FakturaOperationCleanupJob.kt"
)
GATEWAY_PAYMENT_DELEGATE = Path(
    "src/main/kotlin/se/exampleorg/ausn/gateway/integrations/faktura/payments/FakturaPaymentDelegate.kt"
)


@pytest.mark.integration
@pytest.mark.regression
@pytest.mark.xfail(
    reason="Known product mismatch with the contract retention period",
    strict=True,
)
def test_faktura_operation_cleanup_default_retention_is_two_weeks() -> None:
    application = (DBO_INTEGRATION_SOURCE / DBO_APPLICATION).read_text(encoding="utf-8")

    assert "retention-period: ${JOBS_FAKTURA_OPERATIONS_CLEANUP_RETENTION_PERIOD:P2W}" in application


@pytest.mark.integration
@pytest.mark.regression
def test_faktura_operation_cleanup_job_is_scheduled_and_locked() -> None:
    cleanup_job = (DBO_INTEGRATION_SOURCE / DBO_CLEANUP_JOB).read_text(encoding="utf-8")

    assert r'@Scheduled(cron = "\${jobs.faktura-operations-cleanup.cron}")' in cleanup_job
    assert "@SchedulerLock(" in cleanup_job
    assert 'name = "cleanupFakturaOperations"' in cleanup_job


@pytest.mark.integration
@pytest.mark.regression
def test_faktura_draft_payment_logs_selected_account_context() -> None:
    delegate = (FRONT_GATEWAY_SOURCE / GATEWAY_PAYMENT_DELEGATE).read_text(encoding="utf-8")

    info_template = (
        '"Creating draft payment: inn={}, paymentType={}, payerAccountId={}, accountNumber={}, accountsNumber={}"'
    )
    warn_template = '"Payment validation failed: {}; inn={}, payerAccountId={}, accountNumber={}"'

    assert info_template in delegate
    assert warn_template in delegate
    assert (
        "inn,\n"
        "                    requestDto.paymentType,\n"
        "                    orgInfo.uid,\n"
        "                    orgInfo.account,\n"
        "                    orgInfo.accountsNumber,"
    ) in delegate
    assert (
        "errorMessages,\n"
        "                                inn,\n"
        "                                orgInfo.uid,\n"
        "                                orgInfo.account,"
    ) in delegate
    assert delegate.count("payerAccountId = orgInfo.uid.toLong(),") == 2
