"""
Pytest-тесты для правила категоризатора: ALIMONY_TRANSFER_OUTGOING_4_10_3.

Правило: Перечисление алиментов (счета 40817, 40820, 30232).

Запуск:
    pytest tests/kafka/categorizer/test_alimony_transfer_outgoing_4_10_3.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


RULE_NAME = "ALIMONY_TRANSFER_OUTGOING_4_10_3"


@allure.feature("Kafka Categorizer")
@allure.story("ALIMONY_TRANSFER_OUTGOING_4_10_3 — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "ALIMONY_TRANSFER_OUTGOING_4_10_3/P1.json"),
    ],
)
def test_alimony_transfer_outgoing_4_10_3_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило ALIMONY_TRANSFER_OUTGOING_4_10_3 должно сработать.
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
@allure.story("ALIMONY_TRANSFER_OUTGOING_4_10_3 — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "ALIMONY_TRANSFER_OUTGOING_4_10_3/N1.json"),
    ],
)
def test_alimony_transfer_outgoing_4_10_3_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило ALIMONY_TRANSFER_OUTGOING_4_10_3 НЕ должно сработать.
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
