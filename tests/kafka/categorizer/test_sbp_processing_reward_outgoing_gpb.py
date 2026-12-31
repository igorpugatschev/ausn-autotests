"""Kafka-регрессия правила расхода для вознаграждения ГПБ за обработку СБП."""

from decimal import Decimal
from pathlib import Path
from typing import Literal

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


RULE_NAME = "SBP_PROCESSING_REWARD_OUTGOING_4_7_1_GPB"
DATA_FILE = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME / "P1.json"


def _load_message() -> OperationMessage:
    return OperationMessage.model_validate_json(DATA_FILE.read_text(encoding="utf-8"))


def _decimal(value: object) -> Decimal:
    return Decimal(str(value))


def _assert_expense_markup(
    result: dict[str, object],
    *,
    amount: float,
    foreign_currency_amount: float,
) -> None:
    assert result["found"]
    assert result["ruleName"] == RULE_NAME

    markup_items = result["markupItems"]
    assert isinstance(markup_items, list)
    assert len(markup_items) == 1

    markup_item = markup_items[0]
    assert isinstance(markup_item, dict)
    assert str(markup_item["taxBaseCode"]) == "3"
    assert _decimal(markup_item["taxBaseAmount"]) == _decimal(amount)
    assert _decimal(markup_item["foreignCurrencyAmount"]) == _decimal(foreign_currency_amount)


REWARD_PURPOSES = [
    "Вознаграждение за обработку операции по СБП на сумму 5847.00 рублей",
    "Вознаграждение за обработку операций по СБП за расчётный период",
]

REWARD_BOUNDARY_CASES = [
    ("70601810291812720213", "Вознаграждение за обработку операции по СБП. Возврат ошибочно списанной суммы"),
    ("70601810291812720213", "Вознаграждение за обработку операции по СБП. Сторно ранее списанной суммы"),
    ("70601810291812720213", "Вознаграждение за обработку операции по СБП. Отмена поручения"),
    ("70600810291812720213", "Вознаграждение за обработку операции по СБП на сумму 5847.00 рублей"),
    ("70601810291812720213", "Вознаграждение за проведение операции по СБП на сумму 5847.00 рублей"),
]

REQUIRED_CONDITION_CASES = [
    (
        "INCOMING",
        "present",
        "Вознаграждение за обработку операции по СБП на сумму 5847.00 рублей",
        "SIMPLE_INCOMING",
        "1",
    ),
    ("OUTGOING", "present", None, "SIMPLE_OUTGOING", "5"),
    (
        "OUTGOING",
        "missing_account",
        "Вознаграждение за обработку операции по СБП на сумму 5847.00 рублей",
        "SIMPLE_OUTGOING",
        "5",
    ),
    (
        "OUTGOING",
        "missing_recipient",
        "Вознаграждение за обработку операции по СБП на сумму 5847.00 рублей",
        "SIMPLE_OUTGOING",
        "5",
    ),
]


@allure.feature("Kafka Categorizer")
@allure.story("SBP processing reward")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "payment_purpose",
    REWARD_PURPOSES,
    ids=["singular-operation", "plural-operations"],
)
def test_sbp_processing_reward_marks_expense(
    kafka_client: KafkaCategorizerClient,
    payment_purpose: str,
) -> None:
    message = _load_message()
    message.body.paymentPurpose = payment_purpose
    assert message.body.foreignCurrencyAmount is not None

    result = kafka_client.send_and_verify(message=message, expected_rule=RULE_NAME, timeout=30.0)

    _assert_expense_markup(
        result,
        amount=message.body.amount,
        foreign_currency_amount=message.body.foreignCurrencyAmount,
    )


@allure.feature("Kafka Categorizer")
@allure.story("SBP processing reward boundaries")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    ("recipient_account", "payment_purpose"),
    REWARD_BOUNDARY_CASES,
    ids=["return", "reversal", "cancellation", "adjacent-account", "inexact-purpose"],
)
def test_sbp_processing_reward_rejects_non_contract_conditions(
    kafka_client: KafkaCategorizerClient,
    recipient_account: str,
    payment_purpose: str,
) -> None:
    message = _load_message()
    assert message.body.recipient is not None
    message.body.recipient.account = recipient_account
    message.body.paymentPurpose = payment_purpose

    result = kafka_client.send_and_verify(message=message, expected_rule=None, timeout=30.0)

    assert result["found"]
    assert result["ruleName"] != RULE_NAME


@allure.feature("Kafka Categorizer")
@allure.story("Required conditions for the SBP processing reward")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    (
        "cash_flow_direction",
        "recipient_mode",
        "payment_purpose",
        "expected_rule",
        "expected_tax_base_code",
    ),
    REQUIRED_CONDITION_CASES,
    ids=["incoming", "missing-purpose", "missing-recipient-account", "missing-recipient"],
)
def test_sbp_processing_reward_requires_all_contract_conditions(
    kafka_client: KafkaCategorizerClient,
    cash_flow_direction: Literal["INCOMING", "OUTGOING"],
    recipient_mode: Literal["present", "missing_account", "missing_recipient"],
    payment_purpose: str | None,
    expected_rule: str,
    expected_tax_base_code: str,
) -> None:
    message = _load_message()
    message.body.cashFlowDirection = cash_flow_direction
    message.body.paymentPurpose = payment_purpose

    if recipient_mode == "missing_recipient":
        message.body.recipient = None
    else:
        assert message.body.recipient is not None
        if recipient_mode == "missing_account":
            message.body.recipient.account = None

    result = kafka_client.send_and_verify(message=message, expected_rule=expected_rule, timeout=30.0)

    assert result["found"]
    assert result["ruleName"] == expected_rule
    markup_items = result["markupItems"]
    assert isinstance(markup_items, list)
    assert len(markup_items) == 1
    markup_item = markup_items[0]
    assert isinstance(markup_item, dict)
    assert str(markup_item["taxBaseCode"]) == expected_tax_base_code
