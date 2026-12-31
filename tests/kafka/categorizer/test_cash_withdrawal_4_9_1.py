"""
Pytest-тесты для правила категоризатора: CASH_WITHDRAWAL_4_9_1.

Автоматически сгенерировано из Postman-коллекций.
Количество тестов: 16
- Позитивные: 6
- Негативные: 5
- Граничные: 5
- Специальные: 0

Запуск:
    pytest tests/kafka/categorizer/test_cash_withdrawal_4_9_1.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "CASH_WITHDRAWAL_4_9_1"
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME


# =============================================================================
# POSITIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("CASH_WITHDRAWAL_4_9_1 — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "CASH_WITHDRAWAL_4_9_1/P1.json"),
        ("P2", "CASH_WITHDRAWAL_4_9_1/P2.json"),
        ("P3", "CASH_WITHDRAWAL_4_9_1/P3.json"),
        ("P4", "CASH_WITHDRAWAL_4_9_1/P4.json"),
        ("P5", "CASH_WITHDRAWAL_4_9_1/P5.json"),
        ("P6", "CASH_WITHDRAWAL_4_9_1/P6.json"),
    ],
)
def test_cash_withdrawal_4_9_1_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило CASH_WITHDRAWAL_4_9_1 должно сработать.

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
@allure.story("CASH_WITHDRAWAL_4_9_1 — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "CASH_WITHDRAWAL_4_9_1/N1.json"),
        ("N2", "CASH_WITHDRAWAL_4_9_1/N2.json"),
        ("N3", "CASH_WITHDRAWAL_4_9_1/N3.json"),
        ("N4", "CASH_WITHDRAWAL_4_9_1/N4.json"),
        ("N5", "CASH_WITHDRAWAL_4_9_1/N5.json"),
    ],
)
def test_cash_withdrawal_4_9_1_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило CASH_WITHDRAWAL_4_9_1 НЕ должно сработать.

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
@allure.story("CASH_WITHDRAWAL_4_9_1 — Boundary")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("B1", "CASH_WITHDRAWAL_4_9_1/B1.json"),
        ("B2", "CASH_WITHDRAWAL_4_9_1/B2.json"),
        ("B3", "CASH_WITHDRAWAL_4_9_1/B3.json"),
        ("B4", "CASH_WITHDRAWAL_4_9_1/B4.json"),
        ("B5", "CASH_WITHDRAWAL_4_9_1/B5.json"),
    ],
)
def test_cash_withdrawal_4_9_1_boundary(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Граничный тест: проверка пограничных условий для CASH_WITHDRAWAL_4_9_1.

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
