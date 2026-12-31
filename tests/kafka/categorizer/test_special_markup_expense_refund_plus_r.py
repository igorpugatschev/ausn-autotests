"""
Pytest-тесты для правила категоризатора: SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R.

Автоматически сгенерировано из Postman-коллекций.
Количество тестов: 14
- Позитивные: 5
- Негативные: 5
- Граничные: 4
- Специальные: 0

Запуск:
    pytest tests/kafka/categorizer/test_special_markup_expense_refund_plus_r.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R"
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME


# =============================================================================
# POSITIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R/P1.json"),
        ("P2", "SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R/P2.json"),
        ("P3", "SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R/P3.json"),
        ("P4", "SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R/P4.json"),
        ("P5", "SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R/P5.json"),
    ],
)
def test_special_markup_expense_refund_plus_r_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R должно сработать.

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
@allure.story("SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R/N1.json"),
        ("N2", "SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R/N2.json"),
        ("N3", "SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R/N3.json"),
        ("N4", "SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R/N4.json"),
        ("N5", "SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R/N5.json"),
    ],
)
def test_special_markup_expense_refund_plus_r_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R НЕ должно сработать.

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
@allure.story("SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R — Boundary")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("B1", "SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R/B1.json"),
        ("B2", "SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R/B2.json"),
        ("B3", "SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R/B3.json"),
        ("B4", "SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R/B4.json"),
    ],
)
def test_special_markup_expense_refund_plus_r_boundary(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Граничный тест: проверка пограничных условий для SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R.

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
