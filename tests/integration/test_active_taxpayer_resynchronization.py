from __future__ import annotations

import os
from pathlib import Path

import pytest

from src.testing.product_regression_gate import assert_daily_refresh_configuration
from src.testing.product_regression_gate import run_product_regression


PRODUCT_SOURCE = Path(os.getenv("AUSN_DBO_INTEGRATION_SOURCE", r"C:\work\ausn\ausn-dbo-integration"))


@pytest.mark.integration
@pytest.mark.regression
@pytest.mark.active_taxpayer_resynchronization
def test_active_taxpayer_refresh_has_daily_schedule() -> None:
    assert_daily_refresh_configuration(PRODUCT_SOURCE)


@pytest.mark.integration
@pytest.mark.regression
@pytest.mark.product_regression
@pytest.mark.active_taxpayer_resynchronization
def test_active_taxpayer_resynchronization_product_gate(tmp_path: Path) -> None:
    if os.getenv("AUSN_QA_RUN_PRODUCT_REGRESSION", "").lower() != "true":
        pytest.skip("Set AUSN_QA_RUN_PRODUCT_REGRESSION=true to run isolated Gradle product tests")

    result = run_product_regression(PRODUCT_SOURCE, tmp_path)

    assert "BUILD SUCCESSFUL" in result.stdout
