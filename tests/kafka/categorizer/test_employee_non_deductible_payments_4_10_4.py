"""
Pytest-тесты для правила категоризатора: EMPLOYEE_NON_DEDUCTIBLE_PAYMENTS_4_10_4.

4.10.4: Необлагаемые выплаты работникам/исполнителям.
Condition:
  OUTGOING + recipient.account.startsWith('40817','47422','40820','40702','30232')
  + paymentPurpose contains keywords: 'матпомощь', 'прочие выплаты', etc.
Priority: 5

Запуск:
    pytest tests/kafka/categorizer/test_employee_non_deductible_payments_4_10_4.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


RULE_NAME = "EMPLOYEE_NON_DEDUCTIBLE_PAYMENTS_4_10_4"
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME


@allure.feature("Kafka Categorizer")
@allure.story("EMPLOYEE_NON_DEDUCTIBLE_PAYMENTS_4_10_4 — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "EMPLOYEE_NON_DEDUCTIBLE_PAYMENTS_4_10_4/P1.json"),
    ],
)
def test_employee_non_deductible_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: EMPLOYEE_NON_DEDUCTIBLE срабатывает при:
    - recipient.account.startsWith('40817', '40702', etc.)
    - paymentPurpose contains 'матпомощь' или similar

    Args:
        case_id: ID тест-кейса
        json_file: Путь к JSON-файлу с сообщением
    """
    data_path = Path(__file__).parent.parent.parent / "data" / "categorizer" / json_file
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
@allure.story("EMPLOYEE_NON_DEDUCTIBLE_PAYMENTS_4_10_4 — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "EMPLOYEE_NON_DEDUCTIBLE_PAYMENTS_4_10_4/N1.json"),
        ("N2", "EMPLOYEE_NON_DEDUCTIBLE_PAYMENTS_4_10_4/N2.json"),
    ],
)
def test_employee_non_deductible_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: EMPLOYEE_NON_DEDUCTIBLE НЕ срабатывает.

    Args:
        case_id: ID тест-кейса
        json_file: Путь к JSON-файлу с сообщением
    """
    data_path = Path(__file__).parent.parent.parent / "data" / "categorizer" / json_file
    message = OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))

    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=None,
        timeout=30.0,
    )

    assert result["found"], f"Результат категоризации должен быть найден (case: {case_id})"
    assert result["ruleName"] != RULE_NAME, f"Правило {RULE_NAME} НЕ должно сработать, но сработало (case: {case_id})"
