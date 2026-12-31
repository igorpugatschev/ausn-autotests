"""
Pytest-тесты для правила категоризатора: SIMPLE_OUTGOING.

Автоматически сгенерировано из Postman-коллекций.
Количество тестов: 29
- Позитивные: 8
- Негативные: 11
- Граничные: 5
- Специальные: 5

Запуск:
    pytest tests/kafka/categorizer/test_simple_outgoing.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "SIMPLE_OUTGOING"
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME


# =============================================================================
# POSITIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("SIMPLE_OUTGOING — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "SIMPLE_OUTGOING/P1.json"),
        ("P2", "SIMPLE_OUTGOING/P2.json"),
        ("P3", "SIMPLE_OUTGOING/P3.json"),
        ("P4", "SIMPLE_OUTGOING/P4.json"),
        ("P5", "SIMPLE_OUTGOING/P5.json"),
        ("P6", "SIMPLE_OUTGOING/P6.json"),
        ("P7", "SIMPLE_OUTGOING/P7.json"),
        ("P8", "SIMPLE_OUTGOING/P8.json"),
    ],
)
def test_simple_outgoing_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило SIMPLE_OUTGOING должно сработать.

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
@allure.story("SIMPLE_OUTGOING — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "SIMPLE_OUTGOING/N1.json"),
        ("N10", "SIMPLE_OUTGOING/N10.json"),
        ("N11", "SIMPLE_OUTGOING/N11.json"),
        ("N2", "SIMPLE_OUTGOING/N2.json"),
        ("N3", "SIMPLE_OUTGOING/N3.json"),
        ("N4", "SIMPLE_OUTGOING/N4.json"),
        ("N5", "SIMPLE_OUTGOING/N5.json"),
        ("N6", "SIMPLE_OUTGOING/N6.json"),
        ("N7", "SIMPLE_OUTGOING/N7.json"),
        ("N8", "SIMPLE_OUTGOING/N8.json"),
        ("N9", "SIMPLE_OUTGOING/N9.json"),
    ],
)
def test_simple_outgoing_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило SIMPLE_OUTGOING НЕ должно сработать.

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
@allure.story("SIMPLE_OUTGOING — Boundary")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("B1", "SIMPLE_OUTGOING/B1.json"),
        ("B2", "SIMPLE_OUTGOING/B2.json"),
        ("B3", "SIMPLE_OUTGOING/B3.json"),
        ("B4", "SIMPLE_OUTGOING/B4.json"),
        ("B5", "SIMPLE_OUTGOING/B5.json"),
    ],
)
def test_simple_outgoing_boundary(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Граничный тест: проверка пограничных условий для SIMPLE_OUTGOING.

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
@allure.story("SIMPLE_OUTGOING — Special")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("S1", "SIMPLE_OUTGOING/S1.json"),
        ("S2", "SIMPLE_OUTGOING/S2.json"),
        ("S3", "SIMPLE_OUTGOING/S3.json"),
        ("S4", "SIMPLE_OUTGOING/S4.json"),
        ("S5", "SIMPLE_OUTGOING/S5.json"),
    ],
)
def test_simple_outgoing_special(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Специальный тест: особые сценарии для SIMPLE_OUTGOING.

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
