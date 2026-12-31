"""
Pytest-тесты для правила категоризатора: OUTGOING_GOODS_SERVICES_4_1_1.

Автоматически сгенерировано из Postman-коллекций.
Количество baseline-тестов: 35
- Позитивные: 16
- Негативные: 9
- Граничные: 5
- Специальные: 5

Запуск:
    pytest tests/kafka/categorizer/test_outgoing_goods_services_4_1_1.py -v
"""

from decimal import Decimal
from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "OUTGOING_GOODS_SERVICES_4_1_1"
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME
SECURITY_DEPOSIT_RULE_NAME = "SECURITY_DEPOSIT_OUTGOING_4_18_3"


def _load_message() -> OperationMessage:
    """Загружает валидный шаблон операции для параметризованной матрицы."""
    return OperationMessage.model_validate_json((DATA_DIR / "P1.json").read_text(encoding="utf-8"))


def _assert_single_markup(
    result: dict[str, object],
    *,
    expected_tax_base_code: str,
    expected_amount: float,
) -> None:
    """Проверяет единственную разметку с точными кодом и суммой."""
    markup_items = result["markupItems"]
    assert isinstance(markup_items, list)
    assert len(markup_items) == 1

    markup_item = markup_items[0]
    assert isinstance(markup_item, dict)
    assert markup_item["taxBaseCode"] == expected_tax_base_code
    assert Decimal(str(markup_item["taxBaseAmount"])) == Decimal(str(expected_amount))


# =============================================================================
# CONTRACT MATRIX
# =============================================================================


OUTGOING_CONTRACT_CASES = [
    ("expanded_prefix_40502", "40502810000123456789", "Оплата за товар"),
    ("expanded_prefix_40602", "40602810000123456789", "Оплата за товар"),
    ("payment_agreement_contract", "40702810000123456789", "Опл. согл. дог."),
    ("payment_order", "40702810000123456789", "Опл. заказ"),
    ("payment_request", "40702810000123456789", "Опл. заявк"),
    ("payment_invoice", "40702810000123456789", "Опл. сч."),
    ("payment_contract", "40702810000123456789", "Опл. дог."),
    ("latin_c_account_word", "40702810420000092532", "Оплата по cчету №118324 от 10 июня 2026 года"),
    ("latin_c_account_word_yo", "40702810420000092532", "Оплата по cчёту №118324 от 10 июня 2026 года"),
    ("latin_c_paired_invoice_payment", "40702810900000000099", "Оплата cчету №118324"),
    ("latin_c_paired_invoice_payment_yo", "40702810900000000099", "Оплата cчёту №118324"),
    ("legacy_prefix_407", "40702810000123456789", "Оплата за товар"),
    ("legacy_prefix_40802", "40802810000123456789", "Оплата за товар"),
]

OUTGOING_NEAR_MISS_CASES = [
    ("neighbor_prefix_40501", "40501810000123456789", "Оплата за товар"),
    ("neighbor_prefix_40601", "40601810000123456789", "Оплата за товар"),
    ("missing_payment_marker_agreement", "40702810000123456789", "Согласование договора"),
    ("missing_payment_marker_order", "40702810000123456789", "Заказ № 42"),
    ("missing_payment_marker_request", "40702810000123456789", "Заявка № 42"),
    ("missing_payment_marker_invoice", "40702810000123456789", "Сч № 42"),
    ("missing_payment_marker_contract", "40702810000123456789", "Договор № 42"),
]

SECURITY_DEPOSIT_CASES = [
    ("security_deposit_singular", "Оплата за товар. Обеспечение по ГК"),
    ("security_deposit_plural", "Оплата за товар. Обеспечения по ГК"),
]


@allure.feature("Kafka Categorizer")
@allure.story("Outgoing payment for goods, work, or services")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    ("case_id", "recipient_account", "payment_purpose"),
    OUTGOING_CONTRACT_CASES,
)
def test_outgoing_goods_services_contract_matrix(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    recipient_account: str,
    payment_purpose: str,
) -> None:
    """Проверяет расширенные префиксы, маркеры назначения и legacy-совместимость."""
    message = _load_message()
    assert message.body.recipient is not None
    message.body.recipient.account = recipient_account
    message.body.paymentPurpose = payment_purpose

    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=RULE_NAME,
        timeout=30.0,
    )

    assert result["found"], f"Результат категоризации должен быть найден (case: {case_id})"
    assert result["ruleName"] == RULE_NAME, (
        f"Ожидалось правило {RULE_NAME}, получено: {result['ruleName']} (case: {case_id})"
    )
    _assert_single_markup(
        result,
        expected_tax_base_code="3",
        expected_amount=message.body.amount,
    )


@allure.feature("Kafka Categorizer")
@allure.story("Outgoing payment rule boundaries")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    ("case_id", "recipient_account", "payment_purpose"),
    OUTGOING_NEAR_MISS_CASES,
)
def test_outgoing_goods_services_contract_near_miss(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    recipient_account: str,
    payment_purpose: str,
) -> None:
    """Проверяет точные границы новых префиксов и наборов containsAll."""
    message = _load_message()
    assert message.body.recipient is not None
    message.body.recipient.account = recipient_account
    message.body.paymentPurpose = payment_purpose

    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=None,
        timeout=30.0,
    )

    assert result["found"], f"Результат категоризации должен быть найден (case: {case_id})"
    assert result["ruleName"] != RULE_NAME, f"Правило {RULE_NAME} не должно сработать на near-miss (case: {case_id})"


@allure.feature("Kafka Categorizer")
@allure.story("Security payment priority")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    ("case_id", "payment_purpose"),
    SECURITY_DEPOSIT_CASES,
)
def test_outgoing_goods_services_security_deposit_overlap(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    payment_purpose: str,
) -> None:
    """Проверяет точный fallback обеспечительного платежа при overlap правил."""
    message = _load_message()
    assert message.body.recipient is not None
    message.body.recipient.account = "40502810000123456789"
    message.body.paymentPurpose = payment_purpose

    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=SECURITY_DEPOSIT_RULE_NAME,
        timeout=30.0,
    )

    assert result["found"], f"Результат категоризации должен быть найден (case: {case_id})"
    assert result["ruleName"] == SECURITY_DEPOSIT_RULE_NAME, (
        f"Ожидалось правило {SECURITY_DEPOSIT_RULE_NAME}, получено: {result['ruleName']} (case: {case_id})"
    )
    _assert_single_markup(
        result,
        expected_tax_base_code="5",
        expected_amount=message.body.amount,
    )


# =============================================================================
# POSITIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("OUTGOING_GOODS_SERVICES_4_1_1 — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "OUTGOING_GOODS_SERVICES_4_1_1/P1.json"),
        ("P10", "OUTGOING_GOODS_SERVICES_4_1_1/P10.json"),
        ("P11", "OUTGOING_GOODS_SERVICES_4_1_1/P11.json"),
        ("P12", "OUTGOING_GOODS_SERVICES_4_1_1/P12.json"),
        ("P13", "OUTGOING_GOODS_SERVICES_4_1_1/P13.json"),
        ("P14", "OUTGOING_GOODS_SERVICES_4_1_1/P14.json"),
        ("P15", "OUTGOING_GOODS_SERVICES_4_1_1/P15.json"),
        ("P2", "OUTGOING_GOODS_SERVICES_4_1_1/P2.json"),
        ("P3", "OUTGOING_GOODS_SERVICES_4_1_1/P3.json"),
        ("P4", "OUTGOING_GOODS_SERVICES_4_1_1/P4.json"),
        ("P5", "OUTGOING_GOODS_SERVICES_4_1_1/P5.json"),
        ("P6", "OUTGOING_GOODS_SERVICES_4_1_1/P6.json"),
        ("P7", "OUTGOING_GOODS_SERVICES_4_1_1/P7.json"),
        ("P8", "OUTGOING_GOODS_SERVICES_4_1_1/P8.json"),
        ("P9", "OUTGOING_GOODS_SERVICES_4_1_1/P9.json"),
    ],
)
def test_outgoing_goods_services_4_1_1_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило OUTGOING_GOODS_SERVICES_4_1_1 должно сработать.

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
@allure.story("Advance payment under a work contract")
@pytest.mark.kafka
@pytest.mark.categorizer
def test_outgoing_goods_services_advance_under_construction_contract(
    kafka_client: KafkaCategorizerClient,
) -> None:
    """Проверяет точное правило и разметку для аванса по договору подряда."""
    message = OperationMessage.model_validate_json((DATA_DIR / "P16.json").read_text(encoding="utf-8"))

    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=RULE_NAME,
        timeout=30.0,
    )

    assert result["found"], "Результат категоризации должен быть найден"
    assert result["ruleName"] == RULE_NAME
    _assert_single_markup(
        result,
        expected_tax_base_code="3",
        expected_amount=message.body.amount,
    )


# =============================================================================
# NEGATIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("OUTGOING_GOODS_SERVICES_4_1_1 — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "OUTGOING_GOODS_SERVICES_4_1_1/N1.json"),
        ("N10", "OUTGOING_GOODS_SERVICES_4_1_1/N10.json"),
        ("N2", "OUTGOING_GOODS_SERVICES_4_1_1/N2.json"),
        ("N3", "OUTGOING_GOODS_SERVICES_4_1_1/N3.json"),
        ("N4", "OUTGOING_GOODS_SERVICES_4_1_1/N4.json"),
        ("N5", "OUTGOING_GOODS_SERVICES_4_1_1/N5.json"),
        ("N6", "OUTGOING_GOODS_SERVICES_4_1_1/N6.json"),
        ("N7", "OUTGOING_GOODS_SERVICES_4_1_1/N7.json"),
        ("N9", "OUTGOING_GOODS_SERVICES_4_1_1/N9.json"),
    ],
)
def test_outgoing_goods_services_4_1_1_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило OUTGOING_GOODS_SERVICES_4_1_1 НЕ должно сработать.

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


# =============================================================================
# BOUNDARY TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("OUTGOING_GOODS_SERVICES_4_1_1 — Boundary")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("B1", "OUTGOING_GOODS_SERVICES_4_1_1/B1.json"),
        ("B2", "OUTGOING_GOODS_SERVICES_4_1_1/B2.json"),
        ("B3", "OUTGOING_GOODS_SERVICES_4_1_1/B3.json"),
        ("B4", "OUTGOING_GOODS_SERVICES_4_1_1/B4.json"),
        ("B5", "OUTGOING_GOODS_SERVICES_4_1_1/B5.json"),
    ],
)
def test_outgoing_goods_services_4_1_1_boundary(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Граничный тест: проверка пограничных условий для OUTGOING_GOODS_SERVICES_4_1_1.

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


# =============================================================================
# SPECIAL TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("OUTGOING_GOODS_SERVICES_4_1_1 — Special")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("S1", "OUTGOING_GOODS_SERVICES_4_1_1/S1.json"),
        ("S2", "OUTGOING_GOODS_SERVICES_4_1_1/S2.json"),
        ("S3", "OUTGOING_GOODS_SERVICES_4_1_1/S3.json"),
        ("S4", "OUTGOING_GOODS_SERVICES_4_1_1/S4.json"),
        ("S5", "OUTGOING_GOODS_SERVICES_4_1_1/S5.json"),
    ],
)
def test_outgoing_goods_services_4_1_1_special(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Специальный тест: особые сценарии для OUTGOING_GOODS_SERVICES_4_1_1.

    Args:
        case_id: ID тест-кейса (S1, S2...)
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
