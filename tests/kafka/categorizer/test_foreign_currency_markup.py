"""Сквозная регрессия валютной разметки правил категоризатора."""

import uuid
from dataclasses import dataclass
from decimal import Decimal

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationBody
from src.models.categorizer import OperationMessage
from src.models.categorizer import OperationSide


@dataclass(frozen=True)
class DirectForeignCurrencyCase:
    rule_name: str
    cash_flow_direction: str
    payment_purpose: str
    tax_base_code: str
    payer_account: str = "40702810100000054321"
    recipient_account: str = "40702810100000099999"


DIRECT_FOREIGN_CURRENCY_CASES = (
    DirectForeignCurrencyCase(
        rule_name="SECURITY_GUARANTEE_REFUND_INCOMING_4_18_5",
        cash_flow_direction="INCOMING",
        payment_purpose="Возврат обеспечительного платежа по контракту",
        tax_base_code="5",
    ),
    DirectForeignCurrencyCase(
        rule_name="BANK_COMMISSION_CASH_WITHDRAWAL_4_7_1_HLYNOV",
        cash_flow_direction="OUTGOING",
        payment_purpose="Комиссия за снятие наличных в чужом банкомате",
        tax_base_code="3",
        recipient_account="30232810600000231770",
    ),
    DirectForeignCurrencyCase(
        rule_name="ACQ_REFUND_OUTGOING_FNS",
        cash_flow_direction="OUTGOING",
        payment_purpose="Возврат товара по терминалу №12345",
        tax_base_code="5",
        recipient_account="30232810500000012345",
    ),
    DirectForeignCurrencyCase(
        rule_name="EMPLOYEE_PAYMENTS_4_10",
        cash_flow_direction="OUTGOING",
        payment_purpose="Заработная плата за июнь 2026 года",
        tax_base_code="3",
        recipient_account="40817810900000000001",
    ),
    DirectForeignCurrencyCase(
        rule_name="EMPLOYEE_NON_DEDUCTIBLE_PAYMENTS_4_10_4",
        cash_flow_direction="OUTGOING",
        payment_purpose="Материальная помощь сотруднику",
        tax_base_code="5",
        recipient_account="40817810900000000001",
    ),
    DirectForeignCurrencyCase(
        rule_name="BANK_COMMISSION_OUTGOING_4_7_1",
        cash_flow_direction="OUTGOING",
        payment_purpose="Комиссия банка за обслуживание счёта",
        tax_base_code="3",
        recipient_account="70601900000000000045",
    ),
    DirectForeignCurrencyCase(
        rule_name="STATE_SUPPORT_INCOMING_4_21_5",
        cash_flow_direction="INCOMING",
        payment_purpose="Перечисление субсидии на развитие бизнеса",
        tax_base_code="1",
        payer_account="03212610000000001845",
    ),
)


def _operation_side(name: str, account: str) -> OperationSide:
    return OperationSide(
        name=name,
        inn="9000000051",
        account=account,
        bic="044525225",
        bankName="QA Bank",
        corAccount="30101810400000000225",
    )


def _build_operation(
    *,
    amount: float,
    cash_flow_direction: str,
    payment_purpose: str,
    currency_code: str,
    exchange_rate: float | None,
    foreign_currency_amount: float | None,
    payer_account: str,
    recipient_account: str,
) -> OperationMessage:
    operation_id = f"qa-fx-{uuid.uuid4().hex}"
    body = OperationBody(
        id=operation_id,
        traceId=f"trace-{operation_id}",
        inn="900000000031",
        amount=amount,
        cashFlowDirection=cash_flow_direction,
        accountNumber="40702810100000054321",
        operationType="17",
        chargeDate="2026-07-14",
        currencyCode=currency_code,
        exchangeRate=exchange_rate,
        foreignCurrencyAmount=foreign_currency_amount,
        paymentPurpose=payment_purpose,
        categorySource="ACCOUNTING",
        payer=_operation_side("QA payer", payer_account),
        recipient=_operation_side("QA recipient", recipient_account),
        operationIdempotencyKey=operation_id,
        operationDocId=operation_id,
    )
    return OperationMessage(type="OPERATION", body=body)


def _decimal(value: object) -> Decimal:
    return Decimal(str(value))


@allure.feature("Kafka Categorizer")
@allure.story("Прямой перенос foreignCurrencyAmount в разметку")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize("foreign_currency_amount", [123.45, None], ids=["fx", "null"])
@pytest.mark.parametrize(
    "case",
    DIRECT_FOREIGN_CURRENCY_CASES,
    ids=[case.rule_name for case in DIRECT_FOREIGN_CURRENCY_CASES],
)
def test_direct_foreign_currency_markup(
    kafka_client: KafkaCategorizerClient,
    case: DirectForeignCurrencyCase,
    foreign_currency_amount: float | None,
) -> None:
    """PKAUSN-1866: валютная сумма переносится, остальные поля не меняются."""
    amount = 12345.67
    message = _build_operation(
        amount=amount,
        cash_flow_direction=case.cash_flow_direction,
        payment_purpose=case.payment_purpose,
        currency_code="USD",
        exchange_rate=100.0,
        foreign_currency_amount=foreign_currency_amount,
        payer_account=case.payer_account,
        recipient_account=case.recipient_account,
    )

    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=case.rule_name,
        timeout=30.0,
    )

    assert result["found"], f"Не найден результат для {case.rule_name}"
    assert result["ruleName"] == case.rule_name
    assert len(result["markupItems"]) == 1
    markup_item = result["markupItems"][0]
    assert str(markup_item["taxBaseCode"]) == case.tax_base_code
    assert _decimal(markup_item["taxBaseAmount"]) == _decimal(amount)
    if foreign_currency_amount is None:
        assert markup_item["foreignCurrencyAmount"] is None
    else:
        assert _decimal(markup_item["foreignCurrencyAmount"]) == _decimal(foreign_currency_amount)


def _build_acquiring_operation(
    *,
    amount: float = 9000.0,
    payment_purpose: str = "Зачисление средств по операциям эквайринга. Сумма комиссии 500.00. Возврат покупки 500.00",
    currency_code: str = "USD",
    exchange_rate: float | None = 100.0,
) -> OperationMessage:
    return _build_operation(
        amount=amount,
        cash_flow_direction="INCOMING",
        payment_purpose=payment_purpose,
        currency_code=currency_code,
        exchange_rate=exchange_rate,
        foreign_currency_amount=90.0 if currency_code != "RUB" else None,
        payer_account="30232810000000000001",
        recipient_account="40702810000000000001",
    )


def _markup_by_code_and_amount(result: dict) -> dict[tuple[str, Decimal], dict]:
    return {(str(item["taxBaseCode"]), _decimal(item["taxBaseAmount"])): item for item in result["markupItems"]}


@allure.feature("Kafka Categorizer")
@allure.story("Валютная разметка эквайринга с разделением суммы")
@pytest.mark.kafka
@pytest.mark.categorizer
def test_acquiring_split_calculates_foreign_currency_for_every_item(
    kafka_client: KafkaCategorizerClient,
) -> None:
    """PKAUSN-1867: доход, комиссия и возврат обогащаются по курсу."""
    result = kafka_client.send_and_verify(
        message=_build_acquiring_operation(),
        expected_rule="ACQUIRING_INCOMING_4_4_1_FNS",
        timeout=30.0,
    )

    assert result["found"]
    assert result["ruleName"] == "ACQUIRING_INCOMING_4_4_1_FNS"
    assert len(result["markupItems"]) == 3
    markup = _markup_by_code_and_amount(result)
    assert set(markup) == {
        ("5", Decimal("10000.00")),
        ("3", Decimal("500.00")),
        ("5", Decimal("500.00")),
    }
    assert _decimal(markup[("5", Decimal("10000.00"))]["foreignCurrencyAmount"]) == Decimal("100.00")
    assert _decimal(markup[("3", Decimal("500.00"))]["foreignCurrencyAmount"]) == Decimal("5.00")
    assert _decimal(markup[("5", Decimal("500.00"))]["foreignCurrencyAmount"]) == Decimal("5.00")


@allure.feature("Kafka Categorizer")
@allure.story("Валютная разметка эквайринга с двумя частями")
@pytest.mark.kafka
@pytest.mark.categorizer
def test_acquiring_two_items_are_enriched(
    kafka_client: KafkaCategorizerClient,
) -> None:
    """PKAUSN-1867: граница >= 2 включает ровно два элемента разметки."""
    result = kafka_client.send_and_verify(
        message=_build_acquiring_operation(
            amount=9500.0,
            payment_purpose="Зачисление средств по операциям эквайринга. Сумма комиссии 500.00",
        ),
        expected_rule="ACQUIRING_INCOMING_4_4_1_FNS",
        timeout=30.0,
    )

    assert result["found"]
    assert result["ruleName"] == "ACQUIRING_INCOMING_4_4_1_FNS"
    assert len(result["markupItems"]) == 2
    markup = _markup_by_code_and_amount(result)
    assert set(markup) == {
        ("5", Decimal("10000.00")),
        ("3", Decimal("500.00")),
    }
    assert _decimal(markup[("5", Decimal("10000.00"))]["foreignCurrencyAmount"]) == Decimal("100.00")
    assert _decimal(markup[("3", Decimal("500.00"))]["foreignCurrencyAmount"]) == Decimal("5.00")


@allure.feature("Kafka Categorizer")
@allure.story("Ограничения валютной разметки эквайринга")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    ("currency_code", "exchange_rate"),
    [("RUB", 100.0), ("USD", None), ("USD", 0.0), ("USD", -1.0)],
    ids=["rub", "rate-null", "rate-zero", "rate-negative"],
)
def test_acquiring_split_does_not_enrich_when_guard_is_not_satisfied(
    kafka_client: KafkaCategorizerClient,
    currency_code: str,
    exchange_rate: float | None,
) -> None:
    result = kafka_client.send_and_verify(
        message=_build_acquiring_operation(currency_code=currency_code, exchange_rate=exchange_rate),
        expected_rule="ACQUIRING_INCOMING_4_4_1_FNS",
        timeout=30.0,
    )

    assert result["found"]
    assert result["ruleName"] == "ACQUIRING_INCOMING_4_4_1_FNS"
    assert len(result["markupItems"]) == 3
    assert all(item["foreignCurrencyAmount"] is None for item in result["markupItems"])


@allure.feature("Kafka Categorizer")
@allure.story("Ограничения валютной разметки эквайринга")
@pytest.mark.kafka
@pytest.mark.categorizer
def test_acquiring_single_item_is_not_enriched(kafka_client: KafkaCategorizerClient) -> None:
    result = kafka_client.send_and_verify(
        message=_build_acquiring_operation(
            amount=10000.0,
            payment_purpose="Зачисление средств по операциям эквайринга",
        ),
        expected_rule="ACQUIRING_INCOMING_4_4_1_FNS",
        timeout=30.0,
    )

    assert result["found"]
    assert result["ruleName"] == "ACQUIRING_INCOMING_4_4_1_FNS"
    assert len(result["markupItems"]) == 1
    assert result["markupItems"][0]["foreignCurrencyAmount"] is None


@allure.feature("Kafka Categorizer")
@allure.story("Округление валютной разметки эквайринга")
@pytest.mark.kafka
@pytest.mark.categorizer
def test_acquiring_split_rounds_half_up_to_two_decimals(kafka_client: KafkaCategorizerClient) -> None:
    result = kafka_client.send_and_verify(
        message=_build_acquiring_operation(
            amount=8.0,
            payment_purpose="Зачисление по эквайрингу. Сумма комиссии 1.00. Возврат покупки 1.00",
            exchange_rate=8.0,
        ),
        expected_rule="ACQUIRING_INCOMING_4_4_1_FNS",
        timeout=30.0,
    )

    assert result["found"]
    assert result["ruleName"] == "ACQUIRING_INCOMING_4_4_1_FNS"
    assert len(result["markupItems"]) == 3
    markup = _markup_by_code_and_amount(result)
    assert _decimal(markup[("5", Decimal("10.00"))]["foreignCurrencyAmount"]) == Decimal("1.25")
    assert _decimal(markup[("3", Decimal("1.00"))]["foreignCurrencyAmount"]) == Decimal("0.13")
    assert _decimal(markup[("5", Decimal("1.00"))]["foreignCurrencyAmount"]) == Decimal("0.13")
