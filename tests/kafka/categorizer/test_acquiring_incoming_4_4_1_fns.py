"""
Pytest-тесты для правила категоризатора: ACQUIRING_INCOMING_4_4_1_FNS.

Состав модуля:
- 10 baseline-сценариев, автоматически сгенерированных из Postman-коллекций:
  - позитивные: 5;
  - негативные: 5.
- 5 сценариев задачи PKAUSN-1882:
  - варианты счетов: 3;
  - проверки защитных ветвей: 2.
- 4 сценария полного маркера договора:
  - полная, legacy и mixed-case формы маркера: 3;
  - отсутствие обязательной подстроки комиссии: 1.

Запуск:
    pytest tests/kafka/categorizer/test_acquiring_incoming_4_4_1_fns.py -v
"""

from decimal import Decimal
from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


RULE_NAME = "ACQUIRING_INCOMING_4_4_1_FNS"
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME


def _decimal(value: object) -> Decimal:
    return Decimal(str(value))


def _load_message(json_file: str) -> OperationMessage:
    data_path = DATA_DIR / json_file
    return OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))


def _markup_amounts(result: dict[str, object]) -> set[tuple[str, Decimal]]:
    items = result["markupItems"]
    assert isinstance(items, list)
    return {(str(item["taxBaseCode"]), _decimal(item["taxBaseAmount"])) for item in items if isinstance(item, dict)}


BRANCH_GUARD_CASES = [
    (
        "30234810371297002004",
        "Расчеты по опер. безнал оплаты с исп. БК Комиссия банка 851.73",
    ),
    (
        "30233810371297002004",
        "Расчеты по операциям банка без обязательного маркера Комиссия банка 851.73",
    ),
]


@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "payer_account",
    ["30233810371297002004", "30302810371297002004", "30232810371297002004"],
    ids=["new-30233", "regression-30302", "regression-30232"],
)
def test_acquiring_beznal_card_accounts(
    kafka_client: KafkaCategorizerClient,
    payer_account: str,
) -> None:
    message = _load_message("P6_PKAUSN_1882_30233.json")
    assert message.body.payer is not None
    message.body.payer.account = payer_account

    result = kafka_client.send_and_verify(message=message, expected_rule=RULE_NAME, timeout=30.0)

    assert result["found"]
    assert result["ruleName"] == RULE_NAME
    assert _markup_amounts(result) == {
        ("3", Decimal("851.73")),
        ("5", Decimal("33245.00")),
    }
    assert all(str(item["taxBaseCode"]) != "1" for item in result["markupItems"])


@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    ("payer_account", "payment_purpose"),
    BRANCH_GUARD_CASES,
    ids=["adjacent-account", "missing-exact-purpose"],
)
def test_acquiring_beznal_card_branch_guards(
    kafka_client: KafkaCategorizerClient,
    payer_account: str,
    payment_purpose: str,
) -> None:
    message = _load_message("P6_PKAUSN_1882_30233.json")
    assert message.body.payer is not None
    message.body.payer.account = payer_account
    message.body.paymentPurpose = payment_purpose

    result = kafka_client.send_and_verify(message=message, expected_rule=None, timeout=30.0)

    assert result["found"]
    assert result["ruleName"] != RULE_NAME


@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "marker_variant",
    ["full-dogovoru", "legacy-dog-dot", "mixed-case"],
)
def test_acquiring_full_contract_marker_splits_commission_and_remainder(
    kafka_client: KafkaCategorizerClient,
    marker_variant: str,
) -> None:
    payment_purpose_by_variant = {
        "full-dogovoru": "Расчеты по договору Э-1822-У. За вычетом комиссии 1614.08, в т.ч. НДС 22%",
        "legacy-dog-dot": "Расчеты по дог. Э-1822-У. Комиссия 1614.08, в т.ч. НДС 22%",
        "mixed-case": "рАсЧеТы По ДоГоВоРу Э-1822-У. КоМиСсИя 1614.08, в т.ч. НДС 22%",
    }
    message = _load_message("P7_FULL_CONTRACT_MARKER.json")
    message.body.paymentPurpose = payment_purpose_by_variant[marker_variant]

    result = kafka_client.send_and_verify(message=message, expected_rule=RULE_NAME, timeout=30.0)

    assert result["found"]
    assert result["ruleName"] == RULE_NAME
    assert _markup_amounts(result) == {
        ("3", Decimal("1614.08")),
        ("5", Decimal("63001.00")),
    }
    assert all(str(item["taxBaseCode"]) != "1" for item in result["markupItems"])


@pytest.mark.kafka
@pytest.mark.categorizer
def test_acquiring_contract_marker_without_commission_uses_fallback_rule(
    kafka_client: KafkaCategorizerClient,
) -> None:
    message = _load_message("P7_FULL_CONTRACT_MARKER.json")
    message.body.paymentPurpose = "Расчеты по договору Э-1822-У без удержаний"

    result = kafka_client.send_and_verify(message=message, expected_rule=None, timeout=30.0)

    assert result["found"]
    assert result["ruleName"] != RULE_NAME


@allure.feature("Kafka Categorizer")
@allure.story("ACQUIRING_INCOMING_4_4_1_FNS — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "ACQUIRING_INCOMING_4_4_1_FNS/P1.json"),
        ("P2", "ACQUIRING_INCOMING_4_4_1_FNS/P2.json"),
        ("P3", "ACQUIRING_INCOMING_4_4_1_FNS/P3.json"),
        ("P4", "ACQUIRING_INCOMING_4_4_1_FNS/P4.json"),
        ("P5", "ACQUIRING_INCOMING_4_4_1_FNS/P5.json"),
    ],
)
def test_acquiring_incoming_4_4_1_fns_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило ACQUIRING_INCOMING_4_4_1_FNS должно сработать.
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
@allure.story("ACQUIRING_INCOMING_4_4_1_FNS — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "ACQUIRING_INCOMING_4_4_1_FNS/N1.json"),
        ("N4", "ACQUIRING_INCOMING_4_4_1_FNS/N4.json"),
        ("N5", "ACQUIRING_INCOMING_4_4_1_FNS/N5.json"),
        ("N6", "ACQUIRING_INCOMING_4_4_1_FNS/N6.json"),
    ],
)
def test_acquiring_incoming_4_4_1_fns_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило ACQUIRING_INCOMING_4_4_1_FNS НЕ должно сработать.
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


@pytest.mark.skip(
    reason="N2.json contains paymentPurpose='Zachislenie sredstv po terminalam ekvayringa ot klientov' which MATCHES rule - incorrect negative test data",
)
def test_acquiring_incoming_4_4_1_fns_negative_n2(
    kafka_client: KafkaCategorizerClient,
):
    """
    N2.json содержит paymentPurpose который СОВПАДАЕТ с правилом ACQUIRING_INCOMING_4_4_1_FNS.
    Это НЕкорректные тестовые данные для negative теста.
    """
    data_path = DATA_DIR / "N2.json"
    message = OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))

    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=None,
        timeout=30.0,
    )

    assert result["found"], "Результат категоризации должен быть найден"
    assert result["ruleName"] != RULE_NAME, f"Правило {RULE_NAME} НЕ должно сработать, но сработало"
