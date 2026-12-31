"""
Pytest-тесты для правила категоризатора: SPECIAL_MARKUP_PARTIAL_REFUND_PLUS_V_INCOMING.

Правило: Частичный возврат +в+ (входящий).

Запуск:
    pytest tests/kafka/categorizer/test_special_markup_partial_refund_plus_v_incoming.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


RULE_NAME = "SPECIAL_MARKUP_PARTIAL_REFUND_PLUS_V_INCOMING"


@allure.feature("Kafka Categorizer")
@allure.story("SPECIAL_MARKUP_PARTIAL_REFUND_PLUS_V_INCOMING — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "SPECIAL_MARKUP_PARTIAL_REFUND_PLUS_V_INCOMING/P1.json"),
    ],
)
def test_special_markup_partial_refund_plus_v_incoming_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило SPECIAL_MARKUP_PARTIAL_REFUND_PLUS_V_INCOMING должно сработать.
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
