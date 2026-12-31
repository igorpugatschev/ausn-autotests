"""
Pytest-тесты для правила категоризатора: SPECIAL_MARKUP_PARTIAL_BASE_PLUS_B_INCOMING.

Правило разделяет сумму операции на две части:
- Сумма из маркера Б → taxBaseCode=1 (налоговая база, Приход)
- Остаток суммы → taxBaseCode=5 (неналоговая база)

Запуск:
    pytest tests/kafka/categorizer/test_special_markup_partial_base_plus_b_incoming.py -v
"""

from pathlib import Path

import allure
import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "SPECIAL_MARKUP_PARTIAL_BASE_PLUS_B_INCOMING"


# =============================================================================
# POSITIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("SPECIAL_MARKUP_PARTIAL_BASE_PLUS_B_INCOMING — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("P1", "SPECIAL_MARKUP_PARTIAL_BASE_PLUS_B_INCOMING/P1.json"),
    ],
)
def test_special_markup_partial_base_plus_b_incoming_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило SPECIAL_MARKUP_PARTIAL_BASE_PLUS_B_INCOMING должно сработать.

    Ожидается split суммы на 2 части:
    - taxBaseCode=1 (Приход) на сумму из маркера Б
    - taxBaseCode=5 (Неналоговая база) на остаток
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
    assert len(result["markupItems"]) == 2, (
        f"Ожидалось 2 markupItems (split), получено: {len(result['markupItems'])} (case: {case_id})"
    )


# =============================================================================
# NEGATIVE TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("SPECIAL_MARKUP_PARTIAL_BASE_PLUS_B_INCOMING — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("N1", "SPECIAL_MARKUP_PARTIAL_BASE_PLUS_B_INCOMING/N1.json"),
        ("N2", "SPECIAL_MARKUP_PARTIAL_BASE_PLUS_B_INCOMING/N2.json"),
        ("N3", "SPECIAL_MARKUP_PARTIAL_BASE_PLUS_B_INCOMING/N3.json"),
    ],
)
def test_special_markup_partial_base_plus_b_incoming_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило SPECIAL_MARKUP_PARTIAL_BASE_PLUS_B_INCOMING НЕ должно сработать.

    N1: Сумма в маркере = 0
    N2: Сумма в маркере > суммы операции
    N3: Два маркера Б в назначении платежа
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


# =============================================================================
# BOUNDARY TESTS
# =============================================================================


@allure.feature("Kafka Categorizer")
@allure.story("SPECIAL_MARKUP_PARTIAL_BASE_PLUS_B_INCOMING — Boundary")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "case_id,json_file",
    [
        ("B1", "SPECIAL_MARKUP_PARTIAL_BASE_PLUS_B_INCOMING/B1.json"),
        ("B2", "SPECIAL_MARKUP_PARTIAL_BASE_PLUS_B_INCOMING/B2.json"),
        ("B3", "SPECIAL_MARKUP_PARTIAL_BASE_PLUS_B_INCOMING/B3.json"),
        ("B4", "SPECIAL_MARKUP_PARTIAL_BASE_PLUS_B_INCOMING/B4.json"),
    ],
)
def test_special_markup_partial_base_plus_b_incoming_boundary(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Граничный тест: SPECIAL_MARKUP_PARTIAL_BASE_PLUS_B_INCOMING.

    B1: Сумма в маркере = сумме операции (всё в налоговую базу)
    B2: Минимальная сумма (0.01)
    B3: Большая часть в налоговой базе
    B4: Ровно половина
    """
    data_path = Path(__file__).parent.parent.parent / "data" / "categorizer" / json_file
    message = OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))

    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=None,
        timeout=30.0,
    )

    assert result["found"], f"Результат категоризации должен быть найден (case: {case_id})"
