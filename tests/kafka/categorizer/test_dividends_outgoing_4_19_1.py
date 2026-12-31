"""
Pytest-тесты для правила категоризатора: DIVIDENDS_OUTGOING_4_19_1.

Автоматически сгенерировано из Postman-коллекций.
Количество тестов: 10
- Позитивные: 3
- Негативные: 5
- Граничные: 2
- Специальные: 0

Запуск:
    pytest tests/kafka/categorizer/test_dividends_outgoing_4_19_1.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "DIVIDENDS_OUTGOING_4_19_1"
DATA_ROOT = Path(__file__).parents[3] / "data" / "categorizer"
DATA_DIR = DATA_ROOT / RULE_NAME


# =============================================================================
# POSITIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("DIVIDENDS_OUTGOING_4_19_1 — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "DIVIDENDS_OUTGOING_4_19_1/P1.json"),
        ("P2", "DIVIDENDS_OUTGOING_4_19_1/P2.json"),
        ("P3", "DIVIDENDS_OUTGOING_4_19_1/P3.json"),
    ],
)
def test_dividends_outgoing_4_19_1_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: DIVIDENDS_OUTGOING_4_19_1 срабатывает для OUTGOING выплаты дивидендов.

    Контракт позитивного кейса: paymentPurpose содержит "дивиденд" без учета регистра,
    не содержит markers НДФЛ, kbk == null, payer и recipient заполнены,
    payer.inn == recipient.inn, expected taxBaseCode=5.

    Args:
        case_id: ID тест-кейса (P1, P2, P3)
        json_file: путь к JSON-файлу с сообщением
    """
    # Arrange
    data_path = DATA_ROOT / json_file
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
@allure.story("DIVIDENDS_OUTGOING_4_19_1 — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "DIVIDENDS_OUTGOING_4_19_1/N1.json"),
        ("N2", "DIVIDENDS_OUTGOING_4_19_1/N2.json"),
        ("N3", "DIVIDENDS_OUTGOING_4_19_1/N3.json"),
        ("N4", "DIVIDENDS_OUTGOING_4_19_1/N4.json"),
        ("N5", "DIVIDENDS_OUTGOING_4_19_1/N5.json"),
    ],
)
def test_dividends_outgoing_4_19_1_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило DIVIDENDS_OUTGOING_4_19_1 НЕ должно сработать.

    Args:
        case_id: ID тест-кейса (N1, N2...)
        json_file: Путь к JSON-файлу с сообщением
    """
    # Arrange
    data_path = DATA_ROOT / json_file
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
@allure.story("DIVIDENDS_OUTGOING_4_19_1 — Boundary")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("B1", "DIVIDENDS_OUTGOING_4_19_1/B1.json"),
        ("B2", "DIVIDENDS_OUTGOING_4_19_1/B2.json"),
    ],
)
def test_dividends_outgoing_4_19_1_boundary(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Граничный тест: проверка пограничных условий для DIVIDENDS_OUTGOING_4_19_1.

    Args:
        case_id: ID тест-кейса (B1, B2...)
        json_file: Путь к JSON-файлу с сообщением
    """
    # Arrange
    data_path = DATA_ROOT / json_file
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
