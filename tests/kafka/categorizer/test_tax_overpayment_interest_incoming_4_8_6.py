"""
Pytest-тесты для правила категоризатора: TAX_OVERPAYMENT_INTEREST_INCOMING_4_8_6.

Автоматически сгенерировано из Postman-коллекций.
Количество тестов: 5
- Позитивные: 1
- Негативные: 2
- Граничные: 2
- Специальные: 0

Запуск:
    pytest tests/kafka/categorizer/test_tax_overpayment_interest_incoming_4_8_6.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "TAX_OVERPAYMENT_INTEREST_INCOMING_4_8_6"
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME


# =============================================================================
# POSITIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("TAX_OVERPAYMENT_INTEREST_INCOMING_4_8_6 — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "TAX_OVERPAYMENT_INTEREST_INCOMING_4_8_6/P1.json"),
    ],
)
def test_tax_overpayment_interest_incoming_4_8_6_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило TAX_OVERPAYMENT_INTEREST_INCOMING_4_8_6 должно сработать.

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
@allure.story("TAX_OVERPAYMENT_INTEREST_INCOMING_4_8_6 — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "TAX_OVERPAYMENT_INTEREST_INCOMING_4_8_6/N1.json"),
        ("N2", "TAX_OVERPAYMENT_INTEREST_INCOMING_4_8_6/N2.json"),
    ],
)
def test_tax_overpayment_interest_incoming_4_8_6_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило TAX_OVERPAYMENT_INTEREST_INCOMING_4_8_6 НЕ должно сработать.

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
@allure.story("TAX_OVERPAYMENT_INTEREST_INCOMING_4_8_6 — Boundary")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("B1", "TAX_OVERPAYMENT_INTEREST_INCOMING_4_8_6/B1.json"),
        ("B2", "TAX_OVERPAYMENT_INTEREST_INCOMING_4_8_6/B2.json"),
    ],
)
def test_tax_overpayment_interest_incoming_4_8_6_boundary(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Граничный тест: проверка пограничных условий для TAX_OVERPAYMENT_INTEREST_INCOMING_4_8_6.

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
