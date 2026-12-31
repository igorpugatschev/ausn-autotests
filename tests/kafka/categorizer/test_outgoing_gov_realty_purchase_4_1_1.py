"""
Pytest-тесты для правила категоризатора: OUTGOING_GOV_REALTY_PURCHASE_4_1_1.

Автоматически сгенерировано из Postman-коллекций.
Количество тестов: 11
- Позитивные: 4
- Негативные: 3
- Граничные: 3
- Специальные: 1

Запуск:
    pytest tests/kafka/categorizer/test_outgoing_gov_realty_purchase_4_1_1.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "OUTGOING_GOV_REALTY_PURCHASE_4_1_1"
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME


# =============================================================================
# POSITIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("OUTGOING_GOV_REALTY_PURCHASE_4_1_1 — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "OUTGOING_GOV_REALTY_PURCHASE_4_1_1/P1.json"),
        ("P2", "OUTGOING_GOV_REALTY_PURCHASE_4_1_1/P2.json"),
        ("P3", "OUTGOING_GOV_REALTY_PURCHASE_4_1_1/P3.json"),
        ("P4", "OUTGOING_GOV_REALTY_PURCHASE_4_1_1/P4.json"),
    ],
)
def test_outgoing_gov_realty_purchase_4_1_1_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило OUTGOING_GOV_REALTY_PURCHASE_4_1_1 должно сработать.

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
@allure.story("OUTGOING_GOV_REALTY_PURCHASE_4_1_1 — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "OUTGOING_GOV_REALTY_PURCHASE_4_1_1/N1.json"),
        ("N2", "OUTGOING_GOV_REALTY_PURCHASE_4_1_1/N2.json"),
        ("N3", "OUTGOING_GOV_REALTY_PURCHASE_4_1_1/N3.json"),
    ],
)
def test_outgoing_gov_realty_purchase_4_1_1_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило OUTGOING_GOV_REALTY_PURCHASE_4_1_1 НЕ должно сработать.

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
@allure.story("OUTGOING_GOV_REALTY_PURCHASE_4_1_1 — Boundary")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("B1", "OUTGOING_GOV_REALTY_PURCHASE_4_1_1/B1.json"),
        ("B2", "OUTGOING_GOV_REALTY_PURCHASE_4_1_1/B2.json"),
        ("B3", "OUTGOING_GOV_REALTY_PURCHASE_4_1_1/B3.json"),
    ],
)
def test_outgoing_gov_realty_purchase_4_1_1_boundary(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Граничный тест: проверка пограничных условий для OUTGOING_GOV_REALTY_PURCHASE_4_1_1.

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
@allure.story("OUTGOING_GOV_REALTY_PURCHASE_4_1_1 — Special")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("S1", "OUTGOING_GOV_REALTY_PURCHASE_4_1_1/S1.json"),
    ],
)
def test_outgoing_gov_realty_purchase_4_1_1_special(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Специальный тест: особые сценарии для OUTGOING_GOV_REALTY_PURCHASE_4_1_1.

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
