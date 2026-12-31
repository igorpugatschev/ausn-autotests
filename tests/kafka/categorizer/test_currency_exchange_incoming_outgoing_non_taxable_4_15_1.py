"""
Pytest-тесты для правила категоризатора: CURRENCY_EXCHANGE_INCOMING_OUTGOING_NON_TAXABLE_4_15_1.

4.15.1: Валютный обмен между собственными счетами.
Condition:
  (cashFlowDirection.name == 'INCOMING' or cashFlowDirection.name == 'OUTGOING')
  and payer/recipient/INN/paymentPurpose are not null
  and payer.inn == recipient.inn
  and (
    paymentPurpose contains all 'исполнена заявка', 'клиента', 'по курсу'
    or contains ('зачисление' or 'списание') and a supported cashless-currency marker
    or contains a conversion marker and ('согл. поручения' or 'согл. распоряжения')
  )
Priority: 2

Запуск:
    pytest tests/kafka/categorizer/test_currency_exchange_incoming_outgoing_non_taxable_4_15_1.py -v
"""

from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Literal

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


RULE_NAME = "CURRENCY_EXCHANGE_INCOMING_OUTGOING_NON_TAXABLE_4_15_1"
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME


@dataclass(frozen=True)
class CurrencyPositiveCase:
    case_id: str
    direction: Literal["INCOMING", "OUTGOING"]
    payment_purpose: str
    foreign_currency_amount: float | None


POSITIVE_CASES = (
    CurrencyPositiveCase(
        "legacy-incoming",
        "INCOMING",
        "Исполнена заявка клиента по курсу 85.50",
        None,
    ),
    CurrencyPositiveCase(
        "legacy-outgoing",
        "OUTGOING",
        "ИСПОЛНЕНА ЗАЯВКА КЛИЕНТА ПО КУРСУ 85.50",
        123.45,
    ),
    CurrencyPositiveCase(
        "cashless-dot",
        "INCOMING",
        "Зачисление средств после покупки безнал.инвал.",
        123.45,
    ),
    CurrencyPositiveCase(
        "cashless-full",
        "OUTGOING",
        "Списание безналичной инвалюты для обязательной продажи",
        123.45,
    ),
    CurrencyPositiveCase(
        "cashless-no-dot-mixed-case",
        "INCOMING",
        "зАчИсЛеНиЕ БЕЗНАЛ ИНВАЛЮТЫ",
        123.45,
    ),
    CurrencyPositiveCase(
        "conversion-operation-order",
        "INCOMING",
        "Операция конвертации согл. поручения № QA-1",
        123.45,
    ),
    CurrencyPositiveCase(
        "conversion-disposal-outgoing",
        "OUTGOING",
        "Конвертация согл. распоряжения № QA-2",
        123.45,
    ),
)

CURRENCY_GUARD_CASES = [
    ("Исполнена заявка клиента по курсу 85.50", True),
    ("Зачисление безнал.инвал.", True),
    ("Конвертация согл. распоряжения", True),
    ("Зачисление средств после покупки", False),
    ("Перевод безналичной инвалюты", False),
    ("Операция конвертации без основания", False),
    ("Платёж согл. поручения без обмена", False),
]


def _decimal(value: object) -> Decimal:
    return Decimal(str(value))


def _load_extended_message() -> OperationMessage:
    data_path = DATA_DIR / "P3_PKAUSN_1877_EXTENDED.json"
    return OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))


def _assert_non_taxable_markup(
    result: dict[str, object],
    *,
    amount: float,
    foreign_currency_amount: float | None,
) -> None:
    items = result["markupItems"]
    assert isinstance(items, list)
    assert len(items) == 1
    item = items[0]
    assert isinstance(item, dict)
    assert str(item["taxBaseCode"]) == "5"
    assert _decimal(item["taxBaseAmount"]) == _decimal(amount)
    if foreign_currency_amount is None:
        assert item["foreignCurrencyAmount"] is None
    else:
        assert _decimal(item["foreignCurrencyAmount"]) == _decimal(foreign_currency_amount)


@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize("case", POSITIVE_CASES, ids=[case.case_id for case in POSITIVE_CASES])
def test_currency_exchange_extended_contract(
    kafka_client: KafkaCategorizerClient,
    case: CurrencyPositiveCase,
) -> None:
    message = _load_extended_message()
    message.body.cashFlowDirection = case.direction
    message.body.paymentPurpose = case.payment_purpose
    message.body.foreignCurrencyAmount = case.foreign_currency_amount

    result = kafka_client.send_and_verify(message=message, expected_rule=RULE_NAME, timeout=30.0)

    assert result["found"]
    assert result["ruleName"] == RULE_NAME
    _assert_non_taxable_markup(
        result,
        amount=message.body.amount,
        foreign_currency_amount=case.foreign_currency_amount,
    )


@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    ("payment_purpose", "different_inn"),
    CURRENCY_GUARD_CASES,
    ids=[
        "legacy-different-inn",
        "cashless-different-inn",
        "conversion-different-inn",
        "action-without-currency",
        "currency-without-action",
        "conversion-without-agreement",
        "agreement-without-conversion",
    ],
)
def test_currency_exchange_contract_guards(
    kafka_client: KafkaCategorizerClient,
    payment_purpose: str,
    different_inn: bool,
) -> None:
    message = _load_extended_message()
    message.body.paymentPurpose = payment_purpose
    assert message.body.payer is not None
    assert message.body.recipient is not None
    if different_inn:
        message.body.recipient.inn = "9000000051"

    result = kafka_client.send_and_verify(message=message, expected_rule=None, timeout=30.0)

    assert result["found"]
    assert result["ruleName"] != RULE_NAME


@allure.feature("Kafka Categorizer")
@allure.story("CURRENCY_EXCHANGE_INCOMING_OUTGOING_NON_TAXABLE_4_15_1 — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "CURRENCY_EXCHANGE_INCOMING_OUTGOING_NON_TAXABLE_4_15_1/P1.json"),
    ],
)
def test_currency_exchange_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: CURRENCY_EXCHANGE срабатывает при:
    - same INN (payer.inn == recipient.inn)
    - paymentPurpose содержит 'исполнена заявка', 'клиента', 'по курсу'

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
@allure.story("CURRENCY_EXCHANGE_INCOMING_OUTGOING_NON_TAXABLE_4_15_1 — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "CURRENCY_EXCHANGE_INCOMING_OUTGOING_NON_TAXABLE_4_15_1/N1.json"),
        ("N2", "CURRENCY_EXCHANGE_INCOMING_OUTGOING_NON_TAXABLE_4_15_1/N2.json"),
    ],
)
def test_currency_exchange_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: CURRENCY_EXCHANGE НЕ срабатывает.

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
