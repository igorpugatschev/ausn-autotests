"""
Pytest-тесты для правила категоризатора: ENS_PAYMENT.

Автоматически сгенерировано из Postman-коллекций.
Количество тестов: 10
- Позитивные: 6
- Негативные: 4
- Граничные: 0
- Специальные: 0

Запуск:
    pytest tests/kafka/categorizer/test_ens_payment.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "ENS_PAYMENT"
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME


# =============================================================================
# POSITIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("ENS_PAYMENT — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("G1", "ENS_PAYMENT/G1.json"),
        ("G2", "ENS_PAYMENT/G2.json"),
        ("G3", "ENS_PAYMENT/G3.json"),
        ("G4", "ENS_PAYMENT/G4.json"),
        ("P1", "ENS_PAYMENT/P1.json"),
        ("P2", "ENS_PAYMENT/P2.json"),
    ],
)
def test_ens_payment_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило ENS_PAYMENT должно сработать.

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
@allure.story("ENS_PAYMENT — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N2", "ENS_PAYMENT/N2.json"),
        ("N3", "ENS_PAYMENT/N3.json"),
        ("N4", "ENS_PAYMENT/N4.json"),
        ("N5", "ENS_PAYMENT/N5.json"),
    ],
)
def test_ens_payment_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило ENS_PAYMENT НЕ должно сработать.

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
