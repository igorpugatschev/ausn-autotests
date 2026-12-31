"""
Pytest-тесты для правила категоризатора: DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1.

Автоматически сгенерировано из Postman-коллекций.
Количество тестов: 6
- Позитивные: 3
- Негативные: 2
- Граничные: 0
- Специальные: 1

Запуск:
    pytest tests/kafka/categorizer/test_deposit_transfer_incoming_outgoing_non_taxable_4_13_1.py -v
"""

import json
from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1"
SELF_PAYOUT_RULE_NAME = "SELF_PAYOUT"
DATA_ROOT = Path(__file__).parents[3] / "data" / "categorizer"
DATA_DIR = DATA_ROOT / RULE_NAME


def _expected_tax_base_code(data_path: Path) -> str:
    data = json.loads(data_path.read_text(encoding="utf-8"))
    return str(data["expected"]["markupItems"][0]["taxBaseCode"])


def _assert_expected_tax_base_code(result: dict, data_path: Path, case_id: str) -> None:
    expected_tax_base_code = _expected_tax_base_code(data_path)
    assert len(result["markupItems"]) > 0, "markupItems не должен быть пустым"
    actual_tax_base_code = result["markupItems"][0].get("taxBaseCode")
    assert actual_tax_base_code == expected_tax_base_code, (
        f"Ожидался taxBaseCode={expected_tax_base_code}, получен: {actual_tax_base_code} (case: {case_id})"
    )


# =============================================================================
# POSITIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1 — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1/P1.json"),
        ("P2", "DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1/P2.json"),
        ("P3", "DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1/P3.json"),
    ],
)
def test_deposit_transfer_incoming_outgoing_non_taxable_4_13_1_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1 должно сработать.

    Args:
        case_id: ID тест-кейса (P1, P2, G1...)
        json_file: Путь к JSON-файлу с сообщением
    """
    # Arrange
    data_path = DATA_ROOT / json_file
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
    _assert_expected_tax_base_code(result=result, data_path=data_path, case_id=case_id)


# =============================================================================
# SPECIAL TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1 — SELF_PAYOUT priority overlap")
@pytest.mark.kafka
@pytest.mark.categorizer
def test_deposit_transfer_incoming_outgoing_non_taxable_4_13_1_overlap_self_payout_priority(
    kafka_client: KafkaCategorizerClient,
):
    """
    Специальный тест: при одновременном выполнении условий SELF_PAYOUT и
    DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1 должен сработать SELF_PAYOUT.
    """
    # Arrange
    data_path = DATA_DIR / "P4.json"
    message = OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))

    # Act
    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=SELF_PAYOUT_RULE_NAME,
        timeout=30.0,
    )

    # Assert
    assert result["found"], "Результат категоризации должен быть найден (case: P4)"
    assert result["ruleName"] == SELF_PAYOUT_RULE_NAME, (
        f"Ожидалось правило {SELF_PAYOUT_RULE_NAME}, получено: {result['ruleName']} (case: P4)"
    )
    _assert_expected_tax_base_code(result=result, data_path=data_path, case_id="P4")


# =============================================================================
# NEGATIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1 — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1/N1.json"),
        ("N2", "DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1/N2.json"),
    ],
)
def test_deposit_transfer_incoming_outgoing_non_taxable_4_13_1_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1 НЕ должно сработать.

    Args:
        case_id: ID тест-кейса (N1, N2...)
        json_file: Путь к JSON-файлу с сообщением
    """
    # Arrange
    data_path = DATA_ROOT / json_file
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
