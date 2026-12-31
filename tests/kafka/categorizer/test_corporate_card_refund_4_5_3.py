"""
Pytest-тесты для правила категоризатора: CORPORATE_CARD_REFUND_4_5_3.

Автоматически сгенерировано из Postman-коллекций.
Количество тестов: 18
- Позитивные: 11
- Негативные: 7
- Граничные: 0
- Специальные: 0

Запуск:
    pytest tests/kafka/categorizer/test_corporate_card_refund_4_5_3.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "CORPORATE_CARD_REFUND_4_5_3"
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME


# =============================================================================
# POSITIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("CORPORATE_CARD_REFUND_4_5_3 — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("G1", "CORPORATE_CARD_REFUND_4_5_3/G1.json"),
        ("G2", "CORPORATE_CARD_REFUND_4_5_3/G2.json"),
        ("G3", "CORPORATE_CARD_REFUND_4_5_3/G3.json"),
        ("G4", "CORPORATE_CARD_REFUND_4_5_3/G4.json"),
        ("G5", "CORPORATE_CARD_REFUND_4_5_3/G5.json"),
        ("P1", "CORPORATE_CARD_REFUND_4_5_3/P1.json"),
        ("P2", "CORPORATE_CARD_REFUND_4_5_3/P2.json"),
        ("P3", "CORPORATE_CARD_REFUND_4_5_3/P3.json"),
        ("P4", "CORPORATE_CARD_REFUND_4_5_3/P4.json"),
        ("P5", "CORPORATE_CARD_REFUND_4_5_3/P5.json"),
        ("P6", "CORPORATE_CARD_REFUND_4_5_3/P6.json"),
    ],
)
def test_corporate_card_refund_4_5_3_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило CORPORATE_CARD_REFUND_4_5_3 должно сработать.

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
@allure.story("CORPORATE_CARD_REFUND_4_5_3 — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "CORPORATE_CARD_REFUND_4_5_3/N1.json"),
        ("N2", "CORPORATE_CARD_REFUND_4_5_3/N2.json"),
        ("N3", "CORPORATE_CARD_REFUND_4_5_3/N3.json"),
        ("N4", "CORPORATE_CARD_REFUND_4_5_3/N4.json"),
        ("N5", "CORPORATE_CARD_REFUND_4_5_3/N5.json"),
        ("N6", "CORPORATE_CARD_REFUND_4_5_3/N6.json"),
        ("N7", "CORPORATE_CARD_REFUND_4_5_3/N7.json"),
    ],
)
def test_corporate_card_refund_4_5_3_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило CORPORATE_CARD_REFUND_4_5_3 НЕ должно сработать.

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
