"""
Pytest-тесты для правила категоризатора: SELF_PAYOUT.

Самовыплата — перевод между собственными счетами.
Direction: INCOMING или OUTGOING
Condition: payer/recipient совпадают по ИНН или имени; paymentPurpose содержит маркер
собственного перевода и не содержит `возврат`/`оплата`.
Priority: 2

Запуск:
    pytest tests/kafka/categorizer/test_self_payout.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


RULE_NAME = "SELF_PAYOUT"
DATA_ROOT = Path(__file__).parents[3] / "data" / "categorizer"
DATA_DIR = DATA_ROOT / RULE_NAME


@allure.feature("Kafka Categorizer")
@allure.story("SELF_PAYOUT — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "SELF_PAYOUT/P1.json"),
        ("P2", "SELF_PAYOUT/P2.json"),
    ],
)
def test_self_payout_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: SELF_PAYOUT срабатывает для самоперевода.

    Args:
        case_id: ID тест-кейса
        json_file: Путь к JSON-файлу с сообщением
    """
    data_path = DATA_ROOT / json_file
    message = OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))

    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=RULE_NAME,
        timeout=30.0,
    )

    assert result["found"], f"Результат категоризации должен быть найден (case: {case_id})"
    assert result["ruleName"] == RULE_NAME, (
        f"Ожидалось правило {RULE_NAME}, получено: {result['ruleName']} (case: {case_id})"
    )
    assert len(result["markupItems"]) > 0, "markupItems не должен быть пустым"


@allure.feature("Kafka Categorizer")
@allure.story("SELF_PAYOUT — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "SELF_PAYOUT/N1.json"),
        ("N2", "SELF_PAYOUT/N2.json"),
    ],
)
def test_self_payout_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: SELF_PAYOUT НЕ срабатывает, когда нет совокупности
    условий самоперевода по контракту.

    Args:
        case_id: ID тест-кейса
        json_file: Путь к JSON-файлу с сообщением
    """
    data_path = DATA_ROOT / json_file
    message = OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))

    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=None,
        timeout=30.0,
    )

    assert result["found"], f"Результат категоризации должен быть найден (case: {case_id})"
    assert result["ruleName"] != RULE_NAME, f"Правило {RULE_NAME} НЕ должно сработать, но сработало (case: {case_id})"
