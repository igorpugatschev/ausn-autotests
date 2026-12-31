"""
Pytest-тесты для правила категоризатора: OUTGOING_RETURN_OF_INCOME_4_5_1.

Автоматически сгенерировано из Postman-коллекций.
Количество тестов: 1
- Позитивные: 0
- Негативные: 1
- Граничные: 0
- Специальные: 0

Запуск:
    pytest tests/kafka/categorizer/test_outgoing_return_of_income_4_5_1.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "OUTGOING_RETURN_OF_INCOME_4_5_1"
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME


# =============================================================================
# POSITIVE TESTS
# =============================================================================


# =============================================================================
# NEGATIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("OUTGOING_RETURN_OF_INCOME_4_5_1 — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "OUTGOING_RETURN_OF_INCOME_4_5_1/N1.json"),
    ],
)
def test_outgoing_return_of_income_4_5_1_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило OUTGOING_RETURN_OF_INCOME_4_5_1 НЕ должно сработать.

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
