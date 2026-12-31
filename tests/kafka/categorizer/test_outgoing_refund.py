"""
Pytest-тесты для правила категоризатора: OUTGOING_REFUND.

ВНИМАНИЕ: Правило ОТКЛЮЧЕНО в БД (enabled=false).
Модуль помечен pytest skip на основании categorizer.rules id=4.
Включение исполнения требует отдельной Jira-задачи и актуализации ожиданий.

Автоматически сгенерировано из Postman-коллекций.
Количество тестов: 10
- Позитивные: 3
- Негативные: 4
- Граничные: 3
- Специальные: 0

Запуск:
    pytest tests/kafka/categorizer/test_outgoing_refund.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "OUTGOING_REFUND"
DATA_DIR = Path(__file__).parent.parent.parent.parent / "data" / "categorizer" / RULE_NAME


# =============================================================================
# SKIP REASON
# =============================================================================

pytestmark = pytest.mark.skip(
    reason="Правило OUTGOING_REFUND отключено в БД (enabled=false). "
    "См. categorizer.rules: id=4. Для включения требуется Jira-задача.",
)


# =============================================================================
# POSITIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("OUTGOING_REFUND — Positive (SKIPPED)")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "OUTGOING_REFUND/P1.json"),
        ("P2", "OUTGOING_REFUND/P2.json"),
        ("P3", "OUTGOING_REFUND/P3.json"),
    ],
)
def test_outgoing_refund_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило OUTGOING_REFUND должно сработать.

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
@allure.story("OUTGOING_REFUND — Negative (SKIPPED)")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "OUTGOING_REFUND/N1.json"),
        ("N2", "OUTGOING_REFUND/N2.json"),
        ("N3", "OUTGOING_REFUND/N3.json"),
        ("N4", "OUTGOING_REFUND/N4.json"),
    ],
)
def test_outgoing_refund_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило OUTGOING_REFUND НЕ должно сработать.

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

    # Assert
    assert result["found"], f"Результат категоризации должен быть найден (case: {case_id})"
    assert result["ruleName"] != RULE_NAME, f"Правило {RULE_NAME} НЕ должно сработать, но сработало (case: {case_id})"


# =============================================================================
# BOUNDARY TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("OUTGOING_REFUND — Boundary (SKIPPED)")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("B1", "OUTGOING_REFUND/B1.json"),
        ("B2", "OUTGOING_REFUND/B2.json"),
        ("B3", "OUTGOING_REFUND/B3.json"),
    ],
)
def test_outgoing_refund_boundary(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Граничный тест: проверка пограничных условий для OUTGOING_REFUND.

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
        expected_rule=None,  # Может сработать или нет — проверяем что результат есть
        timeout=30.0,
    )

    # Assert
    assert result["found"], f"Результат категоризации должен быть найден (case: {case_id})"
    # Граничные тесты могут срабатывать на другие правила — это нормально
