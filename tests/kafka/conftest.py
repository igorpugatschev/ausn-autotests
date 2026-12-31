"""
Pytest fixtures для тестов категоризатора Kafka.

Фикстуры предостав:
- kafka_client: клиент для отправки/чтения Kafka-сообщений
- test taxpayers: ИП, ЮЛ, незарегистрированные
- helpers для генерации уникальных ID
"""

import uuid
from pathlib import Path

import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage
from src.models.categorizer import OperationSide


# =============================================================================
# KAFKA CLIENT
# =============================================================================


@pytest.fixture(scope="session")
def kafka_client() -> KafkaCategorizerClient:
    """
    Клиент Kafka для всей сессии тестов.

    Подключается к Redpanda Console API.
    """
    client = KafkaCategorizerClient(
        redpanda_url="http://127.0.0.1:8090",
        timeout=30.0,
        max_retries=10,
        poll_interval=2.0,
    )

    # Health check
    if not client.health_check():
        pytest.skip("Redpanda Console API недоступен")

    yield client

    client.close()


# =============================================================================
# TAXPAYER FIXTURES
# =============================================================================


@pytest.fixture
def active_ip() -> dict:
    """Активный ИП-налогоплательщик."""
    return {
        "inn": "900000000031",
        "name": "ИП Тестовый Пользователь 05",
        "account": "40802810000870003498",
        "bic": "044525787",
        "bank_name": 'ПАО "БАНК УРАЛСИБ"',
        "cor_account": "30101810100000000787",
    }


@pytest.fixture
def active_ul() -> dict:
    """Активный ЮЛ-налогоплательщик."""
    return {
        "inn": "9000000027",
        "name": 'ООО «Тестовая организация 09»',
        "account": "40702810900000001234",
        "bic": "044525787",
        "bank_name": 'ПАО "БАНК УРАЛСИБ"',
        "cor_account": "30101810100000000787",
        "kpp": "770000007",
    }


@pytest.fixture
def counterparty() -> dict:
    """Контрагент для тестов."""
    return {
        "inn": "900000000008",
        "name": "ИП Тестовый Пользователь 04",
        "account": "40802810000870004567",
        "bic": "044525225",
        "bank_name": "ПАО СБЕРБАНК",
        "cor_account": "30101810400000000225",
    }


# =============================================================================
# HELPER FIXTURES
# =============================================================================


@pytest.fixture
def generate_operation_id() -> callable:
    """Генератор уникальных ID операций."""

    def _generate(prefix: str = "test") -> str:
        return f"{prefix}-{uuid.uuid4().hex[:8]}"

    return _generate


@pytest.fixture
def generate_trace_id() -> callable:
    """Генератор уникальных trace ID."""

    def _generate(rule_name: str, test_case: str) -> str:
        return f"trace-{rule_name.lower()}-{test_case.lower()}-{uuid.uuid4().hex[:6]}"

    return _generate


# =============================================================================
# MESSAGE BUILDER FIXTURES
# =============================================================================


@pytest.fixture
def build_operation_message(active_ip: dict, counterparty: dict) -> callable:
    """
    Фабрика для построения сообщений OPERATION.

    Usage:
        msg = build_operation_message(
            amount=10000,
            direction="INCOMING",
            paymentPurpose="Оплата за услуги",
        )
    """

    def _build(
        amount: float,
        direction: str,
        paymentPurpose: str,
        taxpayer: dict | None = None,
        payer: dict | None = None,
        recipient: dict | None = None,
        operation_type: str = "17",
        currencyCode: str = "RUB",
        categorySource: str = "ACCOUNTING",
        extra_fields: dict | None = None,
    ) -> OperationMessage:
        tp = taxpayer or active_ip

        operation_id = f"test-{uuid.uuid4().hex[:8]}"
        trace_id = f"trace-{operation_id}"

        body = {
            "id": operation_id,
            "traceId": trace_id,
            "inn": tp["inn"],
            "amount": amount,
            "cashFlowDirection": direction,
            "accountNumber": tp["account"],
            "operationType": operation_type,
            "currencyCode": currencyCode,
            "paymentPurpose": paymentPurpose,
            "categorySource": categorySource,
            "operationIdempotencyKey": trace_id,
            "operationDocId": operation_id,
        }

        # Добавляем плательщика для INCOMING
        if direction == "INCOMING":
            body["payer"] = OperationSide(**(payer or counterparty)).model_dump()
            body["chargeDate"] = "2026-04-15"

        # Добавляем получателя для OUTGOING
        if direction == "OUTGOING":
            body["recipient"] = OperationSide(**(recipient or counterparty)).model_dump()
            body["drawDate"] = "2026-04-15"

        # Дополнительные поля
        if extra_fields:
            body.update(extra_fields)

        from src.models.categorizer import OperationBody

        return OperationMessage(
            type="OPERATION",
            body=OperationBody(**body),
        )

    return _build


# =============================================================================
# DATA LOADER FIXTURE
# =============================================================================


@pytest.fixture
def load_test_data() -> callable:
    """
    Загрузчик тестовых данных из JSON-файлов.

    Usage:
        data = load_test_data("DEFAULT_RULE", "P1")
    """

    def _load(rule_name: str, test_case: str) -> OperationMessage:
        data_dir = Path(__file__).parent.parent.parent / "data" / "categorizer"
        json_file = data_dir / rule_name / f"{test_case}.json"

        if not json_file.exists():
            pytest.fail(f"Тестовые данные не найдены: {json_file}")

        from src.models.categorizer import OperationMessage

        return OperationMessage.model_validate_json(json_file.read_text(encoding="utf-8"))

    return _load
