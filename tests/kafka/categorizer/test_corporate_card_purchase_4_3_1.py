"""
Pytest-тесты для правила категоризатора: CORPORATE_CARD_PURCHASE_4_3_1.

Автоматически сгенерировано из Postman-коллекций.
Количество тестов: 13
- Позитивные: 7
- Негативные: 6
- Граничные: 0
- Специальные: 0

Запуск:
    pytest tests/kafka/categorizer/test_corporate_card_purchase_4_3_1.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "CORPORATE_CARD_PURCHASE_4_3_1"
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME


# =============================================================================
# POSITIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("CORPORATE_CARD_PURCHASE_4_3_1 — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("G1", "CORPORATE_CARD_PURCHASE_4_3_1/G1.json"),
        ("P1", "CORPORATE_CARD_PURCHASE_4_3_1/P1.json"),
        ("P2", "CORPORATE_CARD_PURCHASE_4_3_1/P2.json"),
        ("P3", "CORPORATE_CARD_PURCHASE_4_3_1/P3.json"),
        ("P4", "CORPORATE_CARD_PURCHASE_4_3_1/P4.json"),
        ("P6", "CORPORATE_CARD_PURCHASE_4_3_1/P6.json"),
        ("P7", "CORPORATE_CARD_PURCHASE_4_3_1/P7.json"),
    ],
)
def test_corporate_card_purchase_4_3_1_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило CORPORATE_CARD_PURCHASE_4_3_1 должно сработать.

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
@allure.story("CORPORATE_CARD_PURCHASE_4_3_1 — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "CORPORATE_CARD_PURCHASE_4_3_1/N1.json"),
        ("N2", "CORPORATE_CARD_PURCHASE_4_3_1/N2.json"),
        ("N3", "CORPORATE_CARD_PURCHASE_4_3_1/N3.json"),
        ("N5", "CORPORATE_CARD_PURCHASE_4_3_1/N5.json"),
        ("N6", "CORPORATE_CARD_PURCHASE_4_3_1/N6.json"),
        ("N7", "CORPORATE_CARD_PURCHASE_4_3_1/N7.json"),
    ],
)
def test_corporate_card_purchase_4_3_1_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило CORPORATE_CARD_PURCHASE_4_3_1 НЕ должно сработать.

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
