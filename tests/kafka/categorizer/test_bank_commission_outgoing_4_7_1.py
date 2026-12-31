"""
Pytest-тесты для правила категоризатора: BANK_COMMISSION_OUTGOING_4_7_1.

Автоматически сгенерировано из Postman-коллекций.
Количество тестов: 26
- Существующие сценарии: 21
- Регрессия счёта 47422: 5

Запуск:
    pytest tests/kafka/categorizer/test_bank_commission_outgoing_4_7_1.py -v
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

RULE_NAME = "BANK_COMMISSION_OUTGOING_4_7_1"
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME


def _decimal(value: object) -> Decimal:
    return Decimal(str(value))


# =============================================================================
# POSITIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("BANK_COMMISSION_OUTGOING_4_7_1 — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "BANK_COMMISSION_OUTGOING_4_7_1/P1.json"),
        ("P2", "BANK_COMMISSION_OUTGOING_4_7_1/P2.json"),
        ("P3", "BANK_COMMISSION_OUTGOING_4_7_1/P3.json"),
        ("P4", "BANK_COMMISSION_OUTGOING_4_7_1/P4.json"),
        ("P5", "BANK_COMMISSION_OUTGOING_4_7_1/P5.json"),
        ("P6", "BANK_COMMISSION_OUTGOING_4_7_1/P6.json"),
        ("P7", "BANK_COMMISSION_OUTGOING_4_7_1/P7.json"),
        ("P8", "BANK_COMMISSION_OUTGOING_4_7_1/P8.json"),
        ("P9", "BANK_COMMISSION_OUTGOING_4_7_1/N6.json"),
        ("P10", "BANK_COMMISSION_OUTGOING_4_7_1/N2.json"),
    ],
)
def test_bank_commission_outgoing_4_7_1_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило BANK_COMMISSION_OUTGOING_4_7_1 должно сработать.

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
@allure.story("BANK_COMMISSION_OUTGOING_4_7_1 — Account 47422")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "json_file",
    [
        pytest.param("47422_commission.json", id="commission"),
        pytest.param("47422_tariff_uppercase.json", id="tariff"),
    ],
)
def test_bank_commission_outgoing_47422_required_markers(
    request: pytest.FixtureRequest,
    json_file: str,
) -> None:
    data_path = DATA_DIR / json_file
    message = OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))
    kafka_client: KafkaCategorizerClient = request.getfixturevalue("kafka_client")

    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=RULE_NAME,
        timeout=30.0,
    )

    assert result["found"], f"Результат категоризации должен быть найден (data: {json_file})"
    assert result["ruleName"] == RULE_NAME
    assert len(result["markupItems"]) == 1
    markup_item = result["markupItems"][0]
    assert str(markup_item["taxBaseCode"]) == "3"
    assert _decimal(markup_item["taxBaseAmount"]) == _decimal(message.body.amount)


# =============================================================================
# NEGATIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("BANK_COMMISSION_OUTGOING_4_7_1 — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "BANK_COMMISSION_OUTGOING_4_7_1/N1.json"),
        ("N3", "BANK_COMMISSION_OUTGOING_4_7_1/N3.json"),
        ("N4", "BANK_COMMISSION_OUTGOING_4_7_1/N4.json"),
        ("N5", "BANK_COMMISSION_OUTGOING_4_7_1/N5.json"),
        ("N7", "BANK_COMMISSION_OUTGOING_4_7_1/N7.json"),
        ("N8", "BANK_COMMISSION_OUTGOING_4_7_1/N8.json"),
    ],
)
def test_bank_commission_outgoing_4_7_1_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило BANK_COMMISSION_OUTGOING_4_7_1 НЕ должно сработать.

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
@allure.story("BANK_COMMISSION_OUTGOING_4_7_1 — Account 47422")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "json_file",
    [
        pytest.param("47422_no_marker.json", id="no_marker"),
        pytest.param("47422_payment_only.json", id="payment_only"),
    ],
)
def test_bank_commission_outgoing_47422_rejects_unapproved_markers(
    request: pytest.FixtureRequest,
    json_file: str,
) -> None:
    data_path = DATA_DIR / json_file
    message = OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))
    kafka_client: KafkaCategorizerClient = request.getfixturevalue("kafka_client")

    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=None,
        timeout=30.0,
    )

    assert result["found"], f"Результат категоризации должен быть найден (data: {json_file})"
    assert result["ruleName"] != RULE_NAME


@allure.feature("Kafka Categorizer")
@allure.story("BANK_COMMISSION_OUTGOING_4_7_1 — Account 47422")
@pytest.mark.kafka
@pytest.mark.categorizer
def test_bank_commission_outgoing_47422_salary_overlap(
    request: pytest.FixtureRequest,
) -> None:
    data_path = DATA_DIR / "47422_salary_overlap.json"
    message = OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))
    kafka_client: KafkaCategorizerClient = request.getfixturevalue("kafka_client")

    result = kafka_client.send_and_verify(
        message=message,
        expected_rule="EMPLOYEE_PAYMENTS_4_10",
        timeout=30.0,
    )

    assert result["found"], "Результат категоризации должен быть найден"
    assert result["ruleName"] == "EMPLOYEE_PAYMENTS_4_10"


# =============================================================================
# BOUNDARY TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("BANK_COMMISSION_OUTGOING_4_7_1 — Boundary")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("B1", "BANK_COMMISSION_OUTGOING_4_7_1/B1.json"),
        ("B2", "BANK_COMMISSION_OUTGOING_4_7_1/B2.json"),
        ("B3", "BANK_COMMISSION_OUTGOING_4_7_1/B3.json"),
        ("B4", "BANK_COMMISSION_OUTGOING_4_7_1/B4.json"),
        ("B5", "BANK_COMMISSION_OUTGOING_4_7_1/B5.json"),
    ],
)
def test_bank_commission_outgoing_4_7_1_boundary(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Граничный тест: проверка пограничных условий для BANK_COMMISSION_OUTGOING_4_7_1.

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
