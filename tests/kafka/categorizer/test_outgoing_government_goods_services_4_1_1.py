"""
Pytest-тесты для правила категоризатора: OUTGOING_GOVERNMENT_GOODS_SERVICES_4_1_1.

Правило: Оплата госзакупок (счета, договоры) - казначейский счёт.

Запуск:
    pytest tests/kafka/categorizer/test_outgoing_government_goods_services_4_1_1.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


RULE_NAME = "OUTGOING_GOVERNMENT_GOODS_SERVICES_4_1_1"


@allure.feature("Kafka Categorizer")
@allure.story("OUTGOING_GOVERNMENT_GOODS_SERVICES_4_1_1 — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "OUTGOING_GOVERNMENT_GOODS_SERVICES_4_1_1/P1.json"),
        ("P2", "OUTGOING_GOVERNMENT_GOODS_SERVICES_4_1_1/P2.json"),
    ],
)
def test_outgoing_government_goods_services_4_1_1_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило OUTGOING_GOVERNMENT_GOODS_SERVICES_4_1_1 должно сработать.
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
@allure.story("OUTGOING_GOVERNMENT_GOODS_SERVICES_4_1_1 — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "OUTGOING_GOVERNMENT_GOODS_SERVICES_4_1_1/N1.json"),
        ("N2", "OUTGOING_GOVERNMENT_GOODS_SERVICES_4_1_1/N2.json"),
    ],
)
def test_outgoing_government_goods_services_4_1_1_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило OUTGOING_GOVERNMENT_GOODS_SERVICES_4_1_1 НЕ должно сработать.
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
@allure.story("OUTGOING_GOVERNMENT_GOODS_SERVICES_4_1_1 — Boundary")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("B1", "OUTGOING_GOVERNMENT_GOODS_SERVICES_4_1_1/B1.json"),
    ],
)
def test_outgoing_government_goods_services_4_1_1_boundary(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Граничный тест: OUTGOING_GOVERNMENT_GOODS_SERVICES_4_1_1.
    """
    data_path = Path(__file__).parent.parent.parent / "data" / "categorizer" / json_file
    message = OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))

    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=None,
        timeout=30.0,
    )

    assert result["found"], f"Результат категоризации должен быть найден (case: {case_id})"
