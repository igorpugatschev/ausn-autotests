"""
Pytest-тесты для правила категоризатора: NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7.

Автоматически сгенерировано из Postman-коллекций.
Количество тестов: 12
- Позитивные: 4
- Негативные: 5
- Граничные: 3
- Специальные: 0

Запуск:
    pytest tests/kafka/categorizer/test_not_tax_base_tax_payment_4_8_2_7.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7"
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME


# =============================================================================
# POSITIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7 — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7/P1.json"),
        ("P2", "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7/P2.json"),
        ("P3", "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7/P3.json"),
        ("P4", "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7/P4.json"),
    ],
)
def test_not_tax_base_tax_payment_4_8_2_7_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7 должно сработать.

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
@allure.story("NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7 — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7/N1.json"),
        ("N2", "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7/N2.json"),
        ("N3", "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7/N3.json"),
        ("N4", "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7/N4.json"),
        ("N5", "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7/N5.json"),
    ],
)
def test_not_tax_base_tax_payment_4_8_2_7_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7 НЕ должно сработать.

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
@allure.story("NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7 — Boundary")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("B1", "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7/B1.json"),
        ("B2", "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7/B2.json"),
        ("B3", "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7/B3.json"),
    ],
)
def test_not_tax_base_tax_payment_4_8_2_7_boundary(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Граничный тест: проверка пограничных условий для NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7.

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
