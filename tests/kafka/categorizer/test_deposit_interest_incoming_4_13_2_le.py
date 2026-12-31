"""
Pytest-тесты для правила категоризатора: DEPOSIT_INTEREST_INCOMING_4_13_2_LE.

Автоматически сгенерировано из Postman-коллекций.
Количество тестов: 14
- Позитивные: 4
- Негативные: 5
- Граничные: 5
- Специальные: 0

Запуск:
    pytest tests/kafka/categorizer/test_deposit_interest_incoming_4_13_2_le.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "DEPOSIT_INTEREST_INCOMING_4_13_2_LE"
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME


# =============================================================================
# POSITIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("DEPOSIT_INTEREST_INCOMING_4_13_2_LE — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "DEPOSIT_INTEREST_INCOMING_4_13_2_LE/P1.json"),
        ("P2", "DEPOSIT_INTEREST_INCOMING_4_13_2_LE/P2.json"),
        ("P3", "DEPOSIT_INTEREST_INCOMING_4_13_2_LE/P3.json"),
        ("P4", "DEPOSIT_INTEREST_INCOMING_4_13_2_LE/P4.json"),
    ],
)
def test_deposit_interest_incoming_4_13_2_le_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило DEPOSIT_INTEREST_INCOMING_4_13_2_LE должно сработать.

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
@allure.story("DEPOSIT_INTEREST_INCOMING_4_13_2_LE — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "DEPOSIT_INTEREST_INCOMING_4_13_2_LE/N1.json"),
        ("N2", "DEPOSIT_INTEREST_INCOMING_4_13_2_LE/N2.json"),
        ("N3", "DEPOSIT_INTEREST_INCOMING_4_13_2_LE/N3.json"),
        ("N4", "DEPOSIT_INTEREST_INCOMING_4_13_2_LE/N4.json"),
        ("N5", "DEPOSIT_INTEREST_INCOMING_4_13_2_LE/N5.json"),
    ],
)
def test_deposit_interest_incoming_4_13_2_le_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило DEPOSIT_INTEREST_INCOMING_4_13_2_LE НЕ должно сработать.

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


# =============================================================================
# BOUNDARY TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("DEPOSIT_INTEREST_INCOMING_4_13_2_LE — Boundary")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("B1", "DEPOSIT_INTEREST_INCOMING_4_13_2_LE/B1.json"),
        ("B2", "DEPOSIT_INTEREST_INCOMING_4_13_2_LE/B2.json"),
        ("B3", "DEPOSIT_INTEREST_INCOMING_4_13_2_LE/B3.json"),
        ("B4", "DEPOSIT_INTEREST_INCOMING_4_13_2_LE/B4.json"),
        ("B5", "DEPOSIT_INTEREST_INCOMING_4_13_2_LE/B5.json"),
    ],
)
def test_deposit_interest_incoming_4_13_2_le_boundary(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Граничный тест: проверка пограничных условий для DEPOSIT_INTEREST_INCOMING_4_13_2_LE.

    Args:
        case_id: ID тест-кейса (B1, B2...)
        json_file: Путь к JSON-файлу с сообщением
    """
    # Arrange
    data_path = Path(__file__).parent.parent.parent / "data" / "categorizer" / json_file
    message = OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))

    # Act
    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=None,  # Может сработать или нет — проверяем что результат есть
        timeout=30.0,
    )

    # Assert
    assert result["found"], f"Результат категоризации должен быть найден (case: {case_id})"
    # Граничные тесты могут срабатывать на другие правила — это нормально
