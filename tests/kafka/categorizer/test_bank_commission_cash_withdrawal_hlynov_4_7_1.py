"""
Kafka-тесты для правила категоризатора:
BANK_COMMISSION_CASH_WITHDRAWAL_4_7_1_HLYNOV.
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


RULE_NAME = "BANK_COMMISSION_CASH_WITHDRAWAL_4_7_1_HLYNOV"
DATA_DIR = Path(__file__).parent.parent.parent.parent / "data" / "categorizer" / RULE_NAME


@allure.feature("Kafka Categorizer")
@allure.story("BANK_COMMISSION_CASH_WITHDRAWAL_4_7_1_HLYNOV - Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "P1.json"),
        ("P2", "P2.json"),
    ],
)
def test_bank_commission_cash_withdrawal_hlynov_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
) -> None:
    data_path = DATA_DIR / json_file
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
    assert result["markupItems"], f"markupItems не должен быть пустым (case: {case_id})"
    assert result["markupItems"][0]["taxBaseCode"] == "3", (
        f"Ожидался taxBaseCode=3 в первом markupItems (case: {case_id})"
    )


@allure.feature("Kafka Categorizer")
@allure.story("BANK_COMMISSION_CASH_WITHDRAWAL_4_7_1_HLYNOV - Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "N1.json"),
        ("N2", "N2.json"),
        ("N3", "N3.json"),
    ],
)
def test_bank_commission_cash_withdrawal_hlynov_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
) -> None:
    data_path = DATA_DIR / json_file
    message = OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))

    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=None,
        timeout=30.0,
    )

    assert result["found"], f"Результат категоризации должен быть найден (case: {case_id})"
    assert result["ruleName"] != RULE_NAME, f"Правило {RULE_NAME} не должно сработать, но сработало (case: {case_id})"
