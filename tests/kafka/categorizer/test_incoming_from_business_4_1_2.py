"""
Pytest-тесты для правила категоризатора: INCOMING_FROM_BUSINESS_4_1_2.

Автоматически сгенерировано из Postman-коллекций.
Количество тестов: 27
- Позитивные: 8
- Негативные: 10
- Граничные: 5
- Специальные: 4

Запуск:
    pytest tests/kafka/categorizer/test_incoming_from_business_4_1_2.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "INCOMING_FROM_BUSINESS_4_1_2"
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME


# =============================================================================
# POSITIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("INCOMING_FROM_BUSINESS_4_1_2 — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "INCOMING_FROM_BUSINESS_4_1_2/P1.json"),
        ("P2", "INCOMING_FROM_BUSINESS_4_1_2/P2.json"),
        ("P3", "INCOMING_FROM_BUSINESS_4_1_2/P3.json"),
        ("P4", "INCOMING_FROM_BUSINESS_4_1_2/P4.json"),
        ("P5", "INCOMING_FROM_BUSINESS_4_1_2/P5.json"),
        ("P6", "INCOMING_FROM_BUSINESS_4_1_2/P6.json"),
        ("P7", "INCOMING_FROM_BUSINESS_4_1_2/P7.json"),
        ("P8", "INCOMING_FROM_BUSINESS_4_1_2/P8.json"),
    ],
)
def test_incoming_from_business_4_1_2_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило INCOMING_FROM_BUSINESS_4_1_2 должно сработать.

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
@allure.story("INCOMING_FROM_BUSINESS_4_1_2 — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "INCOMING_FROM_BUSINESS_4_1_2/N1.json"),
        ("N10", "INCOMING_FROM_BUSINESS_4_1_2/N10.json"),
        ("N2", "INCOMING_FROM_BUSINESS_4_1_2/N2.json"),
        ("N3", "INCOMING_FROM_BUSINESS_4_1_2/N3.json"),
        ("N4", "INCOMING_FROM_BUSINESS_4_1_2/N4.json"),
        ("N5", "INCOMING_FROM_BUSINESS_4_1_2/N5.json"),
        ("N6", "INCOMING_FROM_BUSINESS_4_1_2/N6.json"),
        ("N7", "INCOMING_FROM_BUSINESS_4_1_2/N7.json"),
        ("N8", "INCOMING_FROM_BUSINESS_4_1_2/N8.json"),
        ("N9", "INCOMING_FROM_BUSINESS_4_1_2/N9.json"),
    ],
)
def test_incoming_from_business_4_1_2_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило INCOMING_FROM_BUSINESS_4_1_2 НЕ должно сработать.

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
@allure.story("INCOMING_FROM_BUSINESS_4_1_2 — Boundary")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("B1", "INCOMING_FROM_BUSINESS_4_1_2/B1.json"),
        ("B2", "INCOMING_FROM_BUSINESS_4_1_2/B2.json"),
        ("B3", "INCOMING_FROM_BUSINESS_4_1_2/B3.json"),
        ("B4", "INCOMING_FROM_BUSINESS_4_1_2/B4.json"),
        ("B5", "INCOMING_FROM_BUSINESS_4_1_2/B5.json"),
    ],
)
def test_incoming_from_business_4_1_2_boundary(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Граничный тест: проверка пограничных условий для INCOMING_FROM_BUSINESS_4_1_2.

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
@allure.story("INCOMING_FROM_BUSINESS_4_1_2 — Special")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("S1", "INCOMING_FROM_BUSINESS_4_1_2/S1.json"),
        ("S2", "INCOMING_FROM_BUSINESS_4_1_2/S2.json"),
        ("S3", "INCOMING_FROM_BUSINESS_4_1_2/S3.json"),
        ("S4", "INCOMING_FROM_BUSINESS_4_1_2/S4.json"),
    ],
)
def test_incoming_from_business_4_1_2_special(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Специальный тест: особые сценарии для INCOMING_FROM_BUSINESS_4_1_2.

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
