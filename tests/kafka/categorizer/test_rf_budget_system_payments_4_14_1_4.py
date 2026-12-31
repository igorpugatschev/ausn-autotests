"""
Pytest-тесты для правила категоризатора: RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4.

Автоматически сгенерировано из Postman-коллекций.
Количество тестов: 15
- Позитивные: 3
- Негативные: 9
- Граничные: 3
- Специальные: 0

Запуск:
    pytest tests/kafka/categorizer/test_rf_budget_system_payments_4_14_1_4.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4"
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME


# =============================================================================
# POSITIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4 — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4/P1.json"),
        ("P2", "RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4/P2.json"),
        ("P3", "RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4/P3.json"),
    ],
)
def test_rf_budget_system_payments_4_14_1_4_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4 должно сработать.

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
@allure.story("RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4 — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4/N1.json"),
        ("N2", "RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4/N2.json"),
        ("N3", "RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4/N3.json"),
        ("N4", "RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4/N4.json"),
        ("N5", "RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4/N5.json"),
        ("N6", "RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4/N6.json"),
        ("N7", "RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4/N7.json"),
        ("N8", "RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4/N8.json"),
        ("N9", "RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4/N9.json"),
    ],
)
def test_rf_budget_system_payments_4_14_1_4_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4 НЕ должно сработать.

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
@allure.story("RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4 — Boundary")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("B1", "RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4/B1.json"),
        ("B2", "RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4/B2.json"),
        ("B3", "RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4/B3.json"),
    ],
)
def test_rf_budget_system_payments_4_14_1_4_boundary(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Граничный тест: проверка пограничных условий для RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4.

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
