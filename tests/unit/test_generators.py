"""Unit tests for generator regressions around INN lengths and relative dates."""

from __future__ import annotations

import json
import re
from datetime import date
from datetime import timedelta

import pytest

from src.steps.data_prep import DataPrepSteps
from src.utils.generators import DataGenerator


class _FakeHttpClient:
    """Minimal client stub for DataPrepSteps unit tests."""


def test_generate_inn_ip_returns_12_digits() -> None:
    generator = DataGenerator()

    inn = generator.generate_inn_ip()

    assert inn.isdigit()
    assert len(inn) == 12


def test_generate_inn_ul_returns_10_digits() -> None:
    generator = DataGenerator()

    inn = generator.generate_inn_ul()

    assert inn.isdigit()
    assert len(inn) == 10


def test_parse_date_supports_relative_day_offsets() -> None:
    generator = DataGenerator()

    assert generator._parse_date("-30d") == date.today() - timedelta(days=30)
    assert generator._parse_date("+2d") == date.today() + timedelta(days=2)


def test_parse_date_keeps_today_and_iso_support() -> None:
    generator = DataGenerator()

    assert generator._parse_date("today") == date.today()
    assert generator._parse_date("2026-07-13") == date(2026, 7, 13)


@pytest.mark.parametrize("date_str", ["+-2d", "+2dd"])
def test_parse_date_rejects_malformed_relative_day_offsets(date_str: str) -> None:
    generator = DataGenerator()

    with pytest.raises(ValueError, match=re.escape(f"Invalid isoformat string: '{date_str}'")):
        generator._parse_date(date_str)


def test_data_prep_generates_taxpayer_and_operation_data_with_relative_dates() -> None:
    data_prep = DataPrepSteps(_FakeHttpClient())

    payload = {
        "ipTaxpayer": data_prep.generate_taxpayer_data("ip"),
        "ulTaxpayer": data_prep.generate_taxpayer_data("ul"),
        "operation": data_prep.generate_operation_data("incoming"),
    }

    body = data_prep.generate_json_body(payload)
    decoded = json.loads(body)

    assert decoded["ipTaxpayer"]["inn"].isdigit()
    assert len(decoded["ipTaxpayer"]["inn"]) == 12
    assert len(decoded["ulTaxpayer"]["inn"]) == 10
    assert decoded["ipTaxpayer"]["registrationDate"]
    assert decoded["ulTaxpayer"]["registrationDate"]
    assert decoded["operation"]["operationDate"]
