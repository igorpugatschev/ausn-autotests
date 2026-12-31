"""
Pytest-тесты для правила категоризатора: LOAN_CREDIT_INCOMING_4_11_1.

Автоматически сгенерировано из Postman-коллекций.
Количество тестов: 13
- Позитивные: 5
- Негативные: 3
- Граничные: 3
- Специальные: 2

Запуск:
    pytest tests/kafka/categorizer/test_loan_credit_incoming_4_11_1.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "LOAN_CREDIT_INCOMING_4_11_1"
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME


# =============================================================================
# POSITIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("LOAN_CREDIT_INCOMING_4_11_1 — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "LOAN_CREDIT_INCOMING_4_11_1/P1.json"),
        ("P2", "LOAN_CREDIT_INCOMING_4_11_1/P2.json"),
        ("P3", "LOAN_CREDIT_INCOMING_4_11_1/P3.json"),
        ("P4", "LOAN_CREDIT_INCOMING_4_11_1/P4.json"),
        ("P5", "LOAN_CREDIT_INCOMING_4_11_1/P5.json"),
    ],
)
def test_loan_credit_incoming_4_11_1_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило LOAN_CREDIT_INCOMING_4_11_1 должно сработать.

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
@allure.story("LOAN_CREDIT_INCOMING_4_11_1 — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N2", "LOAN_CREDIT_INCOMING_4_11_1/N2.json"),
        ("N3", "LOAN_CREDIT_INCOMING_4_11_1/N3.json"),
        ("N4", "LOAN_CREDIT_INCOMING_4_11_1/N4.json"),
    ],
)
def test_loan_credit_incoming_4_11_1_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило LOAN_CREDIT_INCOMING_4_11_1 НЕ должно сработать.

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
@allure.story("LOAN_CREDIT_INCOMING_4_11_1 — Boundary")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("B1", "LOAN_CREDIT_INCOMING_4_11_1/B1.json"),
        ("B2", "LOAN_CREDIT_INCOMING_4_11_1/B2.json"),
        ("B3", "LOAN_CREDIT_INCOMING_4_11_1/B3.json"),
    ],
)
def test_loan_credit_incoming_4_11_1_boundary(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Граничный тест: проверка пограничных условий для LOAN_CREDIT_INCOMING_4_11_1.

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


# =============================================================================
# SPECIAL TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("LOAN_CREDIT_INCOMING_4_11_1 — Special")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("S1", "LOAN_CREDIT_INCOMING_4_11_1/S1.json"),
        ("S2", "LOAN_CREDIT_INCOMING_4_11_1/S2.json"),
    ],
)
def test_loan_credit_incoming_4_11_1_special(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Специальный тест: особые сценарии для LOAN_CREDIT_INCOMING_4_11_1.

    Args:
        case_id: ID тест-кейса (S1, S2...)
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
