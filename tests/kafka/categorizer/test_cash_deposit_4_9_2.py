"""
Pytest-тесты для правила категоризатора: CASH_DEPOSIT_4_9_2.

Автоматически сгенерировано из Postman-коллекций.
Количество тестов: 17
- Позитивные: 6
- Негативные: 6
- Граничные: 5
- Специальные: 0

Запуск:
    pytest tests/kafka/categorizer/test_cash_deposit_4_9_2.py -v
"""

import uuid
from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationBody
from src.models.categorizer import OperationMessage
from src.models.categorizer import OperationSide


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "CASH_DEPOSIT_4_9_2"
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME


def _build_20208_operation(
    payment_purpose: str,
    *,
    payer_account: str = "20208900000000000045",
    operation_type: str = "09",
) -> OperationMessage:
    """Создать уникальную OPERATION для PKAUSN-1782 без JSON-fixture."""
    operation_id = f"qa-pkausn-1782-{uuid.uuid4().hex}"
    inn = f"1782{uuid.uuid4().int % 100_000_000:08d}"
    payer = OperationSide(
        name="QA PKAUSN-1782 payer",
        inn="7700000000",
        account=payer_account,
        bic="044525225",
        bankName="QA Bank",
        corAccount="30101810400000000225",
    )
    body = OperationBody(
        id=operation_id,
        traceId=operation_id,
        inn=inn,
        amount=1500.00,
        cashFlowDirection="INCOMING",
        accountNumber="40802810500000000001",
        operationType=operation_type,
        chargeDate="2026-06-30",
        currencyCode="RUB",
        paymentPurpose=payment_purpose,
        categorySource="ACCOUNTING",
        payer=payer,
        operationIdempotencyKey=operation_id,
        operationDocId=operation_id,
    )
    return OperationMessage(type="OPERATION", body=body)


def _tax_base_codes(result: dict) -> set[str]:
    return {str(item.get("taxBaseCode")) for item in result.get("markupItems", [])}


# =============================================================================
# POSITIVE TESTS
# =============================================================================


ATM_CARD_CASES = [
    (
        "atm_cyrillic_card_phrase",
        "Поступления на счета ИП. Собственные средства ИП (80.19). АТМ 123456 по карте МИР 2202.",
    ),
    (
        "atm_latin_card_phrase",
        "Прочие поступления (80.32). ATM 778899 по карте VISA 4400.",
    ),
    (
        "bankomat_card_word",
        "Поступления от продажи товаров (80.02). Банкомат 445566 карте Mastercard 5500.",
    ),
]


@allure.feature("Kafka Categorizer")
@allure.story("CASH_DEPOSIT_4_9_2 — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "CASH_DEPOSIT_4_9_2/P1.json"),
        ("P2", "CASH_DEPOSIT_4_9_2/P2.json"),
        ("P3", "CASH_DEPOSIT_4_9_2/P3.json"),
        ("P4", "CASH_DEPOSIT_4_9_2/P4.json"),
        ("P5", "CASH_DEPOSIT_4_9_2/P5.json"),
        ("P6", "CASH_DEPOSIT_4_9_2/P6.json"),
    ],
)
def test_cash_deposit_4_9_2_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило CASH_DEPOSIT_4_9_2 должно сработать.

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


@allure.feature("Kafka Categorizer")
@allure.story("CASH_DEPOSIT_4_9_2 — PKAUSN-1782 account 20208")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.pkausn_1782
@pytest.mark.parametrize(
    "case_id,payment_purpose",
    ATM_CARD_CASES,
)
def test_cash_deposit_4_9_2_20208_atm_card_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    payment_purpose: str,
) -> None:
    """PKAUSN-1782: 20208 + АТМ/ATM/банкомат + карта -> taxBaseCode=5."""
    message = _build_20208_operation(payment_purpose)

    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=RULE_NAME,
        timeout=30.0,
    )

    assert result["found"], f"Результат категоризации должен быть найден (case: {case_id})"
    assert result["ruleName"] == RULE_NAME, f"Ожидалось правило {RULE_NAME}, получено: {result['ruleName']}"
    assert "5" in _tax_base_codes(result), f"PKAUSN-1782 должен вернуть taxBaseCode=5 (case: {case_id})"


# =============================================================================
# NEGATIVE TESTS
# =============================================================================


ATM_CARD_GUARD_CASES = [
    (
        "missing_card_marker",
        "Поступления на счета ИП. Собственные средства ИП (80.19). АТМ 123456.",
        "20208900000000000045",
    ),
    (
        "missing_atm_marker",
        "Поступления на счета ИП. Собственные средства ИП (80.19). Пополнение по карте МИР 2202.",
        "20208900000000000045",
    ),
    (
        "wrong_account",
        "Поступления на счета ИП. Собственные средства ИП (80.19). АТМ 123456 по карте МИР 2202.",
        "40702810500000000001",
    ),
]


@allure.feature("Kafka Categorizer")
@allure.story("CASH_DEPOSIT_4_9_2 — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N2", "CASH_DEPOSIT_4_9_2/N2.json"),
        ("N3", "CASH_DEPOSIT_4_9_2/N3.json"),
        ("N4", "CASH_DEPOSIT_4_9_2/N4.json"),
        ("N5", "CASH_DEPOSIT_4_9_2/N5.json"),
        ("N6", "CASH_DEPOSIT_4_9_2/N6.json"),
        ("N7", "CASH_DEPOSIT_4_9_2/N7.json"),
    ],
)
def test_cash_deposit_4_9_2_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило CASH_DEPOSIT_4_9_2 НЕ должно сработать.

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


@allure.feature("Kafka Categorizer")
@allure.story("CASH_DEPOSIT_4_9_2 — PKAUSN-1782 marker guards")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.pkausn_1782
@pytest.mark.parametrize(
    "case_id,payment_purpose,payer_account",
    ATM_CARD_GUARD_CASES,
)
def test_cash_deposit_4_9_2_20208_requires_atm_card_and_account(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    payment_purpose: str,
    payer_account: str,
) -> None:
    """PKAUSN-1782: ветка 20208 не должна срабатывать без всех обязательных маркеров."""
    message = _build_20208_operation(payment_purpose, payer_account=payer_account)

    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=None,
        timeout=30.0,
    )

    assert result["found"], f"Результат категоризации должен быть найден (case: {case_id})"
    assert result["ruleName"] != RULE_NAME, f"Правило {RULE_NAME} не должно сработать (case: {case_id})"


# =============================================================================
# BOUNDARY TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("CASH_DEPOSIT_4_9_2 — Boundary")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("B1", "CASH_DEPOSIT_4_9_2/B1.json"),
        ("B2", "CASH_DEPOSIT_4_9_2/B2.json"),
        ("B3", "CASH_DEPOSIT_4_9_2/B3.json"),
        ("B4", "CASH_DEPOSIT_4_9_2/B4.json"),
        ("B5", "CASH_DEPOSIT_4_9_2/B5.json"),
    ],
)
def test_cash_deposit_4_9_2_boundary(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Граничный тест: проверка пограничных условий для CASH_DEPOSIT_4_9_2.

    Args:
        case_id: ID тест-кейса (B1, B2...)
        json_file: Путь к JSON-файлу с сообщением
    """
    # Arrange
    data_path = Path(__file__).parent.parent.parent / "data" / "categorizer" / json_file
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
