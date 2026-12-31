"""Контрактные тесты моделей сообщений категоризатора."""

from src.models.categorizer import OperationBody


def test_operation_body_serializes_exchange_rate() -> None:
    """Курс валюты должен передаваться в OPERATION без потери моделью."""
    body = OperationBody(
        id="operation-with-exchange-rate",
        inn="9000000051",
        amount=10000.0,
        cashFlowDirection="INCOMING",
        accountNumber="40702810000000000001",
        exchangeRate=100.0,
    )

    assert body.model_dump()["exchangeRate"] == 100.0
