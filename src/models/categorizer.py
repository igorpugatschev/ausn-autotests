"""
Pydantic-модели для тестирования категоризатора операций АУСН.

Модели охватывают:
- OPERATION message (входящие сообщения в Kafka)
- CATEGORIZED_OPERATION result (исходящие результаты категоризации)
- Markup items (элементы разметки с taxBaseCode)
"""

from datetime import date
from typing import Literal

from pydantic import BaseModel
from pydantic import Field
from pydantic import field_validator


# =============================================================================
# OPERATION MESSAGE MODELS (operation-categorizer.operation-in)
# =============================================================================


class OperationSide(BaseModel):
    """Модель стороны операции (плательщик/получатель)."""

    name: str | None = Field(None, description="Наименование организации/ИП")
    inn: str | None = Field(None, description="ИНН")
    kpp: str | None = Field(None, description="КПП")
    account: str | None = Field(None, description="Номер счёта")
    bic: str | None = Field(None, description="БИК банка")
    bankName: str | None = Field(None, description="Наименование банка")
    corAccount: str | None = Field(None, alias="corAccount", description="Корреспондентский счёт")

    class Config:
        populate_by_name = True


class OperationBody(BaseModel):
    """Тело операции OPERATION."""

    id: str = Field(..., description="Уникальный ID операции")
    traceId: str | None = Field(None, description="Trace ID для отслеживания")
    inn: str = Field(..., description="ИНН налогоплательщика")
    amount: float = Field(..., description="Сумма операции")
    cashFlowDirection: Literal["INCOMING", "OUTGOING"] = Field(
        ...,
        description="Направление потока: INCOMING/OUTGOING",
    )
    accountNumber: str = Field(..., description="Номер счёта налогоплательщика")
    operationType: str = Field("17", description="Тип операции")
    docNo: str | None = Field(None, description="Номер документа")
    chargeDate: str | None = Field(None, description="Дата списания (формат YYYY-MM-DD)")
    drawDate: str | None = Field(None, description="Дата проведения (формат YYYY-MM-DD)")
    currencyCode: str = Field("RUB", description="Код валюты")
    exchangeRate: float | None = Field(None, description="Курс иностранной валюты")
    paymentPurpose: str | None = Field(None, description="Назначение платежа")
    categorySource: str = Field("ACCOUNTING", description="Источник категоризации")
    payer: OperationSide | None = Field(None, description="Плательщик")
    recipient: OperationSide | None = Field(None, description="Получатель")
    kbk: str | None = Field(None, description="КБК")
    operationIdempotencyKey: str | None = Field(None, description="Ключ идемпотентности")
    operationDocId: str | None = Field(None, description="ID документа операции")
    foreignCurrencyAmount: float | None = Field(None, description="Сумма в иностранной валюте")

    @field_validator("chargeDate", "drawDate")
    @classmethod
    def validate_date_format(cls, v: str | None) -> str | None:
        """Проверка формата даты YYYY-MM-DD."""
        if v is not None:
            try:
                date.fromisoformat(v)
            except ValueError as e:
                raise ValueError(f"Неверный формат даты: {v}, ожидается YYYY-MM-DD") from e
        return v


class OperationMessage(BaseModel):
    """Полное сообщение OPERATION для отправки в Kafka."""

    type: Literal["OPERATION"] = Field("OPERATION", description="Тип сообщения")
    body: OperationBody = Field(..., description="Тело операции")


# =============================================================================
# CATEGORIZED OPERATION MODELS (operation-categorizer.operation-out)
# =============================================================================


class MarkupItem(BaseModel):
    """Элемент разметки начисления."""

    taxBaseCode: str = Field(..., description="Код объекта налогообложения (1-5)")
    categoryCode: str | None = Field(None, description="Код категории")
    taxBaseAmount: float | None = Field(None, description="Сумма по объекту налогообложения")
    foreignCurrencyAmount: float | None = Field(None, description="Сумма в ин. валюте")

    @field_validator("taxBaseCode")
    @classmethod
    def validate_tax_base_code(cls, v: str) -> str:
        """Проверка что taxBaseCode в диапазоне 1-5."""
        if v not in {"1", "2", "3", "4", "5"}:
            # Принимаем и строки, и числа (convert to string)
            try:
                code = int(v)
                if 1 <= code <= 5:
                    return str(code)
            except ValueError:
                pass
            raise ValueError(f"taxBaseCode должен быть 1-5, получено: {v}")
        return v


class CategorizedOperationBody(BaseModel):
    """Тело результата категоризации CATEGORIZED_OPERATION."""

    operationTraceId: str = Field(..., description="Trace ID операции")
    operationId: str = Field(..., description="ID операции")
    statusCode: str = Field(..., description="Статус обработки")
    statusMessage: str | None = Field(None, description="Сообщение статуса")
    categorySource: str = Field(..., description="Источник категоризации")
    markupItems: list[MarkupItem] = Field(..., description="Элементы разметки")
    operationIdempotencyKey: str = Field(..., description="Ключ идемпотентности")
    operationDocId: str = Field(..., description="ID документа операции")
    amount: float = Field(..., description="Сумма операции")
    ruleName: str | None = Field(None, description="Название сработавшего правила")
    ruleId: int | None = Field(None, description="ID сработавшего правила")


class CategorizedOperationMessage(BaseModel):
    """Полное сообщение CATEGORIZED_OPERATION из Kafka."""

    type: Literal["CATEGORIZED_OPERATION"] = Field(
        "CATEGORIZED_OPERATION",
        description="Тип сообщения",
    )
    body: CategorizedOperationBody = Field(..., description="Тело результата")


# =============================================================================
# KAFKA MESSAGE WRAPPER (для отправки через Redpanda Console API)
# =============================================================================


class KafkaMessageWrapper(BaseModel):
    """Обёртка для отправки сообщения через Redpanda Console API."""

    topic: str = Field(..., description="Kafka топик")
    partitionId: int = Field(-1, description="ID партиции (-1 = авто)")
    compression: str = Field(
        "COMPRESSION_TYPE_UNCOMPRESSED",
        description="Тип компрессии",
    )
    key: dict[str, str] = Field(
        default_factory=lambda: {"encoding": "PAYLOAD_ENCODING_TEXT"},
        description="Ключ сообщения",
    )
    value: dict[str, str] = Field(
        ...,
        description="Значение сообщения (data в base64)",
    )
