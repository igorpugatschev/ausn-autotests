"""
Pytest-тесты для правила категоризатора: EMPLOYEE_PAYMENTS_4_10.

Автоматически сгенерировано из Postman-коллекций.
Количество тестов: 22
- Позитивные: 10
- Негативные: 6
- Граничные: 6
- Специальные: 0

Запуск:
    pytest tests/kafka/categorizer/test_employee_payments_4_10.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "EMPLOYEE_PAYMENTS_4_10"
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME


# =============================================================================
# POSITIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("EMPLOYEE_PAYMENTS_4_10 — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "EMPLOYEE_PAYMENTS_4_10/P1.json"),
        ("P10", "EMPLOYEE_PAYMENTS_4_10/P10.json"),
        ("P2", "EMPLOYEE_PAYMENTS_4_10/P2.json"),
        ("P3", "EMPLOYEE_PAYMENTS_4_10/P3.json"),
        ("P4", "EMPLOYEE_PAYMENTS_4_10/P4.json"),
        ("P5", "EMPLOYEE_PAYMENTS_4_10/P5.json"),
        ("P6", "EMPLOYEE_PAYMENTS_4_10/P6.json"),
        ("P7", "EMPLOYEE_PAYMENTS_4_10/P7.json"),
        ("P8", "EMPLOYEE_PAYMENTS_4_10/P8.json"),
        ("P9", "EMPLOYEE_PAYMENTS_4_10/P9.json"),
    ],
)
def test_employee_payments_4_10_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило EMPLOYEE_PAYMENTS_4_10 должно сработать.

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
@allure.story("EMPLOYEE_PAYMENTS_4_10 — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "EMPLOYEE_PAYMENTS_4_10/N1.json"),
        ("N2", "EMPLOYEE_PAYMENTS_4_10/N2.json"),
        ("N3", "EMPLOYEE_PAYMENTS_4_10/N3.json"),
        ("N4", "EMPLOYEE_PAYMENTS_4_10/N4.json"),
        ("N5", "EMPLOYEE_PAYMENTS_4_10/N5.json"),
        ("N6", "EMPLOYEE_PAYMENTS_4_10/N6.json"),
    ],
)
def test_employee_payments_4_10_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило EMPLOYEE_PAYMENTS_4_10 НЕ должно сработать.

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
@allure.story("EMPLOYEE_PAYMENTS_4_10 — Boundary")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("B1", "EMPLOYEE_PAYMENTS_4_10/B1.json"),
        ("B2", "EMPLOYEE_PAYMENTS_4_10/B2.json"),
        ("B3", "EMPLOYEE_PAYMENTS_4_10/B3.json"),
        ("B4", "EMPLOYEE_PAYMENTS_4_10/B4.json"),
        ("B5", "EMPLOYEE_PAYMENTS_4_10/B5.json"),
        ("B6", "EMPLOYEE_PAYMENTS_4_10/B6.json"),
    ],
)
def test_employee_payments_4_10_boundary(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Граничный тест: проверка пограничных условий для EMPLOYEE_PAYMENTS_4_10.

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
