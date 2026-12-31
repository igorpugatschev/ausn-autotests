"""
Pytest-тесты для правила категоризатора: SECURITY_DEPOSIT_OUTGOING_4_18_3.

Правило: Обеспечение/залог по контракту (исходящий).

Запуск:
    pytest tests/kafka/categorizer/test_security_deposit_outgoing_4_18_3.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


RULE_NAME = "SECURITY_DEPOSIT_OUTGOING_4_18_3"


@allure.feature("Kafka Categorizer")
@allure.story("SECURITY_DEPOSIT_OUTGOING_4_18_3 — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "SECURITY_DEPOSIT_OUTGOING_4_18_3/P1.json"),
        ("P2", "SECURITY_DEPOSIT_OUTGOING_4_18_3/P2.json"),
    ],
)
def test_security_deposit_outgoing_4_18_3_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило SECURITY_DEPOSIT_OUTGOING_4_18_3 должно сработать.
    """
    data_path = Path(__file__).parent.parent.parent / "data" / "categorizer" / json_file
    message = OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))

    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=RULE_NAME,
        timeout=30.0,
    )

    assert result["found"], f"Результат категоризации должен быть найден (case: {case_id})"
    assert result["ruleName"] == RULE_NAME, (
        f"Ожидалось правило {RULE_NAME}, получено: {result['ruleName']} (case: {case_id})"
    )


@allure.feature("Kafka Categorizer")
@allure.story("SECURITY_DEPOSIT_OUTGOING_4_18_3 — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "SECURITY_DEPOSIT_OUTGOING_4_18_3/N1.json"),
        ("N2", "SECURITY_DEPOSIT_OUTGOING_4_18_3/N2.json"),
    ],
)
def test_security_deposit_outgoing_4_18_3_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило SECURITY_DEPOSIT_OUTGOING_4_18_3 НЕ должно сработать.
    """
    data_path = Path(__file__).parent.parent.parent / "data" / "categorizer" / json_file
    message = OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))

    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=None,
        timeout=30.0,
    )

    assert result["found"], f"Результат категоризации должен быть найден (case: {case_id})"
    assert result["ruleName"] != RULE_NAME, f"Правило {RULE_NAME} НЕ должно сработать, но сработало (case: {case_id})"


@allure.feature("Kafka Categorizer")
@allure.story("SECURITY_DEPOSIT_OUTGOING_4_18_3 — Boundary")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("B1", "SECURITY_DEPOSIT_OUTGOING_4_18_3/B1.json"),
    ],
)
def test_security_deposit_outgoing_4_18_3_boundary(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Граничный тест: SECURITY_DEPOSIT_OUTGOING_4_18_3.
    """
    data_path = Path(__file__).parent.parent.parent / "data" / "categorizer" / json_file
    message = OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))

    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=None,
        timeout=30.0,
    )

    assert result["found"], f"Результат категоризации должен быть найден (case: {case_id})"
