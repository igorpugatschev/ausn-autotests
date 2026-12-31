"""
Pytest-тесты для правила категоризатора: TAXES_FEES_DEDUCTIBLE_4_8_1.

Автоматически сгенерировано из Postman-коллекций.
Количество тестов: 29
- Позитивные: 13
- Негативные: 10
- Граничные: 6
- Специальные: 0

Запуск:
    pytest tests/kafka/categorizer/test_taxes_fees_deductible_4_8_1.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "TAXES_FEES_DEDUCTIBLE_4_8_1"
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME


# =============================================================================
# POSITIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("TAXES_FEES_DEDUCTIBLE_4_8_1 — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("G1", "TAXES_FEES_DEDUCTIBLE_4_8_1/G1.json"),
        ("G2", "TAXES_FEES_DEDUCTIBLE_4_8_1/G2.json"),
        ("G3", "TAXES_FEES_DEDUCTIBLE_4_8_1/G3.json"),
        ("G4", "TAXES_FEES_DEDUCTIBLE_4_8_1/G4.json"),
        ("G5", "TAXES_FEES_DEDUCTIBLE_4_8_1/G5.json"),
        ("G6", "TAXES_FEES_DEDUCTIBLE_4_8_1/G6.json"),
        ("P1", "TAXES_FEES_DEDUCTIBLE_4_8_1/P1.json"),
        ("P2", "TAXES_FEES_DEDUCTIBLE_4_8_1/P2.json"),
        ("P3", "TAXES_FEES_DEDUCTIBLE_4_8_1/P3.json"),
        ("P4", "TAXES_FEES_DEDUCTIBLE_4_8_1/P4.json"),
        ("P5", "TAXES_FEES_DEDUCTIBLE_4_8_1/P5.json"),
        ("P6", "TAXES_FEES_DEDUCTIBLE_4_8_1/P6.json"),
        ("P7", "TAXES_FEES_DEDUCTIBLE_4_8_1/P7.json"),
    ],
)
def test_taxes_fees_deductible_4_8_1_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило TAXES_FEES_DEDUCTIBLE_4_8_1 должно сработать.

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
@allure.story("TAXES_FEES_DEDUCTIBLE_4_8_1 — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "TAXES_FEES_DEDUCTIBLE_4_8_1/N1.json"),
        ("N10", "TAXES_FEES_DEDUCTIBLE_4_8_1/N10.json"),
        ("N2", "TAXES_FEES_DEDUCTIBLE_4_8_1/N2.json"),
        ("N3", "TAXES_FEES_DEDUCTIBLE_4_8_1/N3.json"),
        ("N4", "TAXES_FEES_DEDUCTIBLE_4_8_1/N4.json"),
        ("N5", "TAXES_FEES_DEDUCTIBLE_4_8_1/N5.json"),
        ("N6", "TAXES_FEES_DEDUCTIBLE_4_8_1/N6.json"),
        ("N7", "TAXES_FEES_DEDUCTIBLE_4_8_1/N7.json"),
        ("N8", "TAXES_FEES_DEDUCTIBLE_4_8_1/N8.json"),
        ("N9", "TAXES_FEES_DEDUCTIBLE_4_8_1/N9.json"),
    ],
)
def test_taxes_fees_deductible_4_8_1_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило TAXES_FEES_DEDUCTIBLE_4_8_1 НЕ должно сработать.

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
@allure.story("TAXES_FEES_DEDUCTIBLE_4_8_1 — Boundary")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("B1", "TAXES_FEES_DEDUCTIBLE_4_8_1/B1.json"),
        ("B2", "TAXES_FEES_DEDUCTIBLE_4_8_1/B2.json"),
        ("B3", "TAXES_FEES_DEDUCTIBLE_4_8_1/B3.json"),
        ("B4", "TAXES_FEES_DEDUCTIBLE_4_8_1/B4.json"),
        ("B5", "TAXES_FEES_DEDUCTIBLE_4_8_1/B5.json"),
        ("B6", "TAXES_FEES_DEDUCTIBLE_4_8_1/B6.json"),
    ],
)
def test_taxes_fees_deductible_4_8_1_boundary(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Граничный тест: проверка пограничных условий для TAXES_FEES_DEDUCTIBLE_4_8_1.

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
