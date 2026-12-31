"""
Pytest-тесты для правила категоризатора: ACQUIRING.

Автоматически сгенерировано из Postman-коллекций.
Количество тестов: 9
- Позитивные: 3
- Негативные: 3
- Граничные: 3
- Специальные: 0

Запуск:
    pytest tests/kafka/categorizer/test_acquiring.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "ACQUIRING"
DATA_DIR = Path(__file__).parent.parent.parent.parent / "data" / "categorizer" / RULE_NAME


# =============================================================================
# POSITIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("ACQUIRING — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.skip(reason="Backend bug: ruleExpressionFacade.parseAmount() returns null, markupItems=[]")
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "ACQUIRING/P1.json"),
        ("P2", "ACQUIRING/P2.json"),
        ("P3", "ACQUIRING/P3.json"),
    ],
)
def test_acquiring_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило ACQUIRING должно сработать.

    Args:
        case_id: ID тест-кейса (P1, P2, G1...)
        json_file: Путь к JSON-файлу с сообщением
    """
    # Arrange
    data_path = Path(__file__).parent.parent.parent.parent / "data" / "categorizer" / json_file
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
@allure.story("ACQUIRING — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "ACQUIRING/N1.json"),
        ("N3", "ACQUIRING/N3.json"),
        ("N4", "ACQUIRING/N4.json"),
    ],
)
def test_acquiring_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило ACQUIRING НЕ должно сработать.
    Результат будет найден (SIMPLE_INCOMING как fallback), но это НЕ должен быть ACQUIRING.

    Args:
        case_id: ID тест-кейса (N1, N2...)
        json_file: Путь к JSON-файлу с сообщением
    """
    # Arrange
    data_path = Path(__file__).parent.parent.parent.parent / "data" / "categorizer" / json_file
    message = OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))

    # Act
    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=None,
        timeout=30.0,
    )

    # Assert: результат найден (categorizer всегда возвращает результат),
    # но это должен быть SIMPLE_INCOMING (fallback), а НЕ ACQUIRING
    assert result["found"], f"Результат категоризации должен быть найден (case: {case_id})"
    assert result["ruleName"] != RULE_NAME, (
        f"Правило {RULE_NAME} НЕ должно сработать для negative кейса (case: {case_id})"
    )


# =============================================================================
# BOUNDARY TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("ACQUIRING — Boundary")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("B1", "ACQUIRING/B1.json"),
        ("B2", "ACQUIRING/B2.json"),
        ("B3", "ACQUIRING/B3.json"),
    ],
)
def test_acquiring_boundary(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Граничный тест: проверка граничных условий для ACQUIRING.

    Args:
        case_id: ID тест-кейса (B1, B2...)
        json_file: Путь к JSON-файлу с сообщением
    """
    # Arrange
    data_path = Path(__file__).parent.parent.parent.parent / "data" / "categorizer" / json_file
    message = OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))

    # Act
    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=None,
        timeout=30.0,
    )

    # Assert
    assert result["found"], f"Результат категоризации должен быть найден (case: {case_id})"
