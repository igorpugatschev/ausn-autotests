"""
Pytest-тесты для правила категоризатора: BROKER_BOND_INTEREST_INCOMING_4_23_6.

Автоматически сгенерировано из Postman-коллекций.
Количество тестов: 5
- Позитивные: 3
- Негативные: 2
- Граничные: 0
- Специальные: 0

Запуск:
    pytest tests/kafka/categorizer/test_broker_bond_interest_incoming_4_23_6.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "BROKER_BOND_INTEREST_INCOMING_4_23_6"
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME


# =============================================================================
# POSITIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("BROKER_BOND_INTEREST_INCOMING_4_23_6 — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "BROKER_BOND_INTEREST_INCOMING_4_23_6/P1.json"),
        ("P2", "BROKER_BOND_INTEREST_INCOMING_4_23_6/P2.json"),
        ("P3", "BROKER_BOND_INTEREST_INCOMING_4_23_6/P3.json"),
    ],
)
def test_broker_bond_interest_incoming_4_23_6_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило BROKER_BOND_INTEREST_INCOMING_4_23_6 должно сработать.

    Args:
        case_id: ID тест-кейса (P1, P2, G1...)
        json_file: Путь к JSON-файлу с сообщением
    """
    # Arrange
    data_path = Path(__file__).parent.parent.parent / "data" / "categorizer" / json_file
    message = OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))

    # Act
    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=RULE_NAME,
        timeout=30.0,
    )

    # Assert
    assert result["found"], f"Результат категоризации должен быть найден (case: {case_id})"
    assert result["ruleName"] == RULE_NAME, (
        f"Ожидалось правило {RULE_NAME}, получено: {result['ruleName']} (case: {case_id})"
    )
    assert len(result["markupItems"]) > 0, "markupItems не должен быть пустым"


# =============================================================================
# NEGATIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("BROKER_BOND_INTEREST_INCOMING_4_23_6 — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "BROKER_BOND_INTEREST_INCOMING_4_23_6/N1.json"),
        ("N2", "BROKER_BOND_INTEREST_INCOMING_4_23_6/N2.json"),
    ],
)
def test_broker_bond_interest_incoming_4_23_6_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило BROKER_BOND_INTEREST_INCOMING_4_23_6 НЕ должно сработать.

    Args:
        case_id: ID тест-кейса (N1, N2...)
        json_file: Путь к JSON-файлу с сообщением
    """
    # Arrange
    data_path = Path(__file__).parent.parent.parent / "data" / "categorizer" / json_file
    message = OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))

    # Act
    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=None,
        timeout=30.0,
    )

    # Assert
    assert result["found"], f"Результат категоризации должен быть найден (case: {case_id})"
    assert result["ruleName"] != RULE_NAME, f"Правило {RULE_NAME} НЕ должно сработать, но сработало (case: {case_id})"
