# Консолидированный маппинг операций в Kafka

> **Дата обновления:** 21 апреля 2026 г.  
> **Топик:** `operation-categorizer.operation-in`

---

## Оглавление

1. [Структура сообщения OPERATION](#структура-сообщения-operation)
2. [Маппинг полей](#маппинг-полей)
3. [OperationSide — реквизиты сторон](#operationside--реквизиты-сторон)
4. [SpecificItem — элементы разметки](#specificitem--элементы-разметки)
5. [Коды налоговой базы](#коды-налоговой-базы)
6. [Контекстная обязательность полей](#контекстная-обязательность-полей)
7. [Логика маппинга для ExampleBank/ISimple](#логика-маппинга-для-ExampleBankisimple)
8. [Примеры сообщений](#примеры-сообщений)
9. [JSON Schema валидации](#json-schema-валидации)
10. [Критические бизнес-правила](#критические-бизнес-правила)

---

## Структура сообщения OPERATION

### Формат сообщения

```json
{
  "type": "OPERATION",
  "body": {
    "id": "op-9000000000000",
    "traceId": "trace-12345",
    "inn": "900000000212",
    "amount": 15000.75,
    "docNo": "DOC-12345",
    "drawDate": "2025-11-14",
    "currencyCode": "RUB",
    "exchangeRate": 1.0,
    "foreignCurrencyAmount": 0,
    "payer": { ... },
    "recipient": { ... },
    "chargeDate": "2025-11-15",
    "uin": "90000000000004567890123",
    "paymentPurpose": "Оплата за товары по сч. 12345",
    "creatorStatus": "02",
    "kbk": "18210301000011000110",
    "oktmo": "45305000",
    "taxEvidence": "ТР",
    "taxPeriod": "2025-11",
    "taxDocNumber": "12345",
    "taxDocDate": "2025-11-10",
    "accountNumber": "40702810590000000021",
    "operationType": "01",
    "cashFlowDirection": "INCOMING",
    "categorySource": "ACCOUNTING",
    "markupItems": [ ... ]
  }
}
```

### Обёртка сообщения

Все сообщения в Kafka оборачиваются в `MessageWrapper<T>`:

```java
data class MessageWrapper<T>(
    val type: MessageType,
    val body: T
)
```

Где `MessageType.OPERATION` — тип сообщения.

---

## Маппинг полей

### Основные поля

| № | Поле | Тип | Обязательность | Источник | Описание |
|---|------|-----|----------------|----------|----------|
| 1 | type | String | **Да** | — | Всегда `"OPERATION"` |
| 2 | body | Object | **Да** | Корневой объект | Обёртка для всех полей |
| 3 | id | String | **Да** | OperationEvent.offset | ID изменения операции |
| 4 | traceId | String | **Да** | Operation.id | ID операции в АБС банка |
| 5 | inn | String | **Да** | JWT токен | ИНН налогоплательщика |
| 6 | amount | BigDecimal | **Да** | Operation.turnover-*.turnover-national.value | Сумма в рублях (**всегда положительная**) |
| 7 | docNo | String | Нет | Operation.doc-number | Номер платёжного документа |
| 8 | drawDate | Date | **Да для OUTGOING** | Operation.date | Дата списания со счёта (YYYY-MM-DD) |
| 9 | currencyCode | String | Нет | Operation.turnover-*.turnover-national.currency | Буквенный код валюты (RUB по умолчанию) |
| 10 | exchangeRate | BigDecimal | **Да для валютных** | Operation.swift-message.exchange-rate | Курс валюты |
| 11 | foreignCurrencyAmount | BigDecimal | **Да для валютных** | Operation.turnover-*.value | Сумма в валюте |
| 12 | payer | Object | **Да для OUTGOING** | Appendix.*.payer | Реквизиты плательщика |
| 13 | recipient | Object | Нет | Appendix.*.payee | Реквизиты получателя |
| 14 | chargeDate | Date | **Да для INCOMING** | Operation.date | Дата зачисления на счёт (YYYY-MM-DD) |
| 15 | uin | String | Нет | Appendix.cashless-document.tax-info.charge-id | УИН |
| 16 | paymentPurpose | String | Нет | Appendix.*.payment-info | Назначение платежа |
| 17 | creatorStatus | String | Нет | Appendix.cashless-document.tax-info.payer-type | Статус плательщика |
| 18 | kbk | String | Нет | Appendix.cashless-document.tax-info.budget-code | КБК |
| 19 | oktmo | String | Нет | Appendix.cashless-document.tax-info.region-code | ОКТМО |
| 20 | taxEvidence | String | Нет | Appendix.cashless-document.tax-info.payment-reason | Основание платежа |
| 21 | taxPeriod | String | Нет | Appendix.cashless-document.tax-info.tax-period | Налоговый период |
| 22 | taxDocNumber | String | Нет | Appendix.cashless-document.tax-info.doc-number | Номер документа |
| 23 | taxDocDate | String | Нет | Appendix.cashless-document.tax-info.doc-date | Дата документа |
| 24 | accountNumber | String | **Да** | OperationEvent.account-number | Расчётный счёт клиента |
| 25 | operationType | String | **Да** | Operation.operation-type | Код типа операции |
| 26 | cashFlowDirection | String | **Да** | Operation.saldo-incoming/outgoing | INCOMING / OUTGOING |
| 27 | categorySource | String | Нет | — | ACCOUNTING / MANUAL |
| 28 | markupItems | Array | Нет | — | Разметка (SpecificItem[]) |

---

## OperationSide — реквизиты сторон

### Структура

```json
{
  "name": "ООО \"Контрагент\"",
  "inn": "9000000002",
  "account": "40702810590000000021",
  "corAccount": "30101810400000000225",
  "bic": "044525225",
  "kpp": "770101001",
  "bankName": "ПАО \"Банк\""
}
```

### Маппинг OperationSide

| Поле | Тип | Обязательность | Описание |
|------|-----|----------------|----------|
| name | String | **Да для payer (OUTGOING)** | Наименование организации / ФИО |
| inn | String | Нет | ИНН контрагента |
| account | String | **Да для payer (OUTGOING)** | Счёт контрагента |
| corAccount | String | Нет | Корр. счёт банка |
| bic | String | Нет | БИК банка |
| kpp | String | Нет | КПП организации |
| bankName | String | Нет | Наименование банка |

### Логика выбора сторон

**Для INCOMING:**
- **Payer** = Контрагент (из блока `counterpart...`)
- **Recipient** = Налогоплательщик (из блока `owner...`)

**Для OUTGOING:**
- **Payer** = Налогоплательщик (из блока `owner...`)
- **Recipient** = Контрагент (из блока `counterpart...`)

**Для СБП-платежей** (sbpFpMessageId != null):
- Имя получателя = `corrBrandName`
- Банк получателя = `corrBankName`

---

## SpecificItem — элементы разметки

### Структура

```json
{
  "taxBaseCode": "101",
  "categoryCode": "SALARY",
  "foreignCurrencyAmount": 0,
  "taxBaseAmount": 15000.75
}
```

### Маппинг SpecificItem

| Поле | Тип | Обязательность | Описание |
|------|-----|----------------|----------|
| taxBaseCode | String | **Да** | Код признака налоговой базы |
| categoryCode | String | Нет | Код категории операции |
| foreignCurrencyAmount | BigDecimal | Нет | Сумма в валюте |
| taxBaseAmount | BigDecimal | **Да** | Сумма в рублях |

---

## Коды налоговой базы

| Код | Наименование | Описание |
|-----|--------------|----------|
| 1 | Приход | Операции, увеличивающие налоговую базу |
| 2 | Возврат прихода | Возврат ранее полученных доходов |
| 3 | Расход | Операции, уменьшающие налоговую базу |
| 4 | Возврат расхода | Возврат ранее произведённых расходов |
| 5 | Не налоговая база (ННБ) | Операции, не влияющие на налоговую базу |

### Источники разметки (categorySource)

| Значение | Описание |
|----------|----------|
| ACCOUNTING | Категория проставлена в operation-categorizer (автоматически) |
| MANUAL | Категория проставлена вручную (налогоплательщиком) |

---

## Контекстная обязательность полей

| Поле | INCOMING | OUTGOING |
|------|----------|----------|
| `payer` | Нет | **Да** |
| `recipient` | Нет | Нет |
| `drawDate` | Нет | **Да** |
| `chargeDate` | **Да** | Нет |

---

## Логика маппинга для ExampleBank/ISimple

### Основные поля

| Поле OPERATION | Тип | Источник из API ExampleBank | Логика маппинга |
|----------------|-----|-------------------------|-----------------|
| `type` | String | — | Константа `"OPERATION"` |
| `id` | String | — | Генерируется на стороне Front-модуля |
| `traceId` | String | `extDocId` | Уникальный идентификатор операции в системе банка |
| `inn` | String | — | **Из JWT-токена** (не из API!) |
| `amount` | BigDecimal | `amount` | **Всегда положительная**: `Math.abs(amount)` |
| `docNo` | String | `docNumber` | Номер платёжного документа |
| `accountNumber` | String | `ownerAccountNumber` | Расчётный счёт организации |
| `cashFlowDirection` | String | `charType` | `0` → `"INCOMING"`, `1` → `"OUTGOING"` |
| `drawDate` | Date | `executeStamp` | Обязательно для OUTGOING |
| `chargeDate` | Date | `executeStamp` | Обязательно для INCOMING |
| `currencyCode` | String | `currency` | RUB по умолчанию |
| `paymentPurpose` | String | `details` / `sbpComment` | Для СБП: если `sbpComment != null`, то из него |
| `operationType` | String | `opCode` | Вид операции (например, "01-ПП") |

### Маппинг OperationSide для ExampleBank

| Поле | Источник для payer (OUTGOING) | Источник для recipient (OUTGOING) |
|------|-------------------------------|-----------------------------------|
| `name` | `ownerName` | `counterpartName` |
| `inn` | `ownerInn` | `counterpartInn` |
| `corAccount` | `ownerBankAccount` | `counterpartBankAccount` |
| `account` | `ownerAccountNumber` | `counterpartAccountNumber` |
| `kpp` | `ownerKpp` | `counterpartKpp` |
| `bankName` | `ownerBankName` | `counterpartBankName` |

### Маппинг налоговых полей

| Поле OPERATION | Источник из API ExampleBank |
|----------------|-------------------------|
| `uin` | `uin` |
| `creatorStatus` | `stat` |
| `kbk` | `cbcCode` |
| `oktmo` | `oktmoCode` |
| `taxEvidence` | `payGrndParam` |
| `taxPeriod` | `taxPeriodParam` |
| `taxDocNumber` | `docNumParam` |
| `taxDocDate` | `docDateParam` (формат: "dd.MM.yyyy" или "0") |

---

## Примеры сообщений

### Пример 1: Входящая операция (INCOMING)

```json
{
  "type": "OPERATION",
  "body": {
    "id": "op-9000000000000",
    "traceId": "trace-12345",
    "inn": "900000000212",
    "amount": 15000.75,
    "docNo": "DOC-12345",
    "chargeDate": "2025-11-15",
    "currencyCode": "RUB",
    "exchangeRate": 1.0,
    "foreignCurrencyAmount": 0,
    "payer": {
      "name": "ООО \"Плательщик 123\"",
      "inn": "234567890123",
      "account": "40702810590000000022",
      "bic": "041234567",
      "bankName": "Банк 123"
    },
    "recipient": {
      "name": "ООО \"Получатель 123\"",
      "inn": "900000000212",
      "account": "40702810590000000021",
      "bic": "041234567",
      "bankName": "Банк 123"
    },
    "paymentPurpose": "Оплата за товары по сч. 12345",
    "accountNumber": "40702810590000000021",
    "operationType": "01",
    "cashFlowDirection": "INCOMING",
    "categorySource": "ACCOUNTING",
    "markupItems": [
      {
        "taxBaseCode": "1",
        "categoryCode": "SALE",
        "taxBaseAmount": 15000.75
      }
    ]
  }
}
```

### Пример 2: Исходящая операция (OUTGOING)

```json
{
  "type": "OPERATION",
  "body": {
    "id": "op-9876543210987",
    "traceId": "trace-67890",
    "inn": "900000000212",
    "amount": 25000.00,
    "docNo": "DOC-67890",
    "drawDate": "2025-11-14",
    "currencyCode": "RUB",
    "payer": {
      "name": "ООО \"Налогоплательщик\"",
      "inn": "900000000212",
      "account": "40702810590000000021",
      "bic": "041234567",
      "bankName": "Банк 123"
    },
    "recipient": {
      "name": "ООО \"Контрагент\"",
      "inn": "987654321098",
      "account": "40702810598765432109",
      "bic": "049876543",
      "bankName": "Банк 456"
    },
    "paymentPurpose": "Оплата по договору №123 от 01.11.2025",
    "accountNumber": "40702810590000000021",
    "operationType": "01",
    "cashFlowDirection": "OUTGOING",
    "categorySource": "ACCOUNTING",
    "markupItems": [
      {
        "taxBaseCode": "3",
        "categoryCode": "PURCHASE",
        "taxBaseAmount": 25000.00
      }
    ]
  }
}
```

---

## JSON Schema валидации

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "title": "OPERATION Message Body Schema",
  "required": ["id", "traceId", "inn", "amount", "cashFlowDirection", "accountNumber"],
  "properties": {
    "id": { "type": "string", "minLength": 1 },
    "traceId": { "type": "string", "minLength": 1 },
    "inn": { "type": "string", "pattern": "^[0-9]{10,12}$" },
    "amount": { "type": "number", "exclusiveMinimum": 0 },
    "docNo": { "type": "string" },
    "drawDate": {
      "type": "string",
      "format": "date",
      "description": "Обязателен при cashFlowDirection = OUTGOING"
    },
    "chargeDate": {
      "type": "string",
      "format": "date",
      "description": "Обязателен при cashFlowDirection = INCOMING"
    },
    "currencyCode": { "type": "string", "default": "RUB" },
    "exchangeRate": { "type": "number" },
    "foreignCurrencyAmount": { "type": "number" },
    "payer": { "$ref": "#/$defs/OperationSide" },
    "recipient": { "$ref": "#/$defs/OperationSide" },
    "uin": { "type": "string" },
    "paymentPurpose": { "type": "string" },
    "creatorStatus": { "type": "string" },
    "kbk": { "type": "string" },
    "oktmo": { "type": "string" },
    "taxEvidence": { "type": "string" },
    "taxPeriod": { "type": "string" },
    "taxDocNumber": { "type": "string" },
    "taxDocDate": {
      "type": "string",
      "anyOf": [
        { "format": "date" },
        { "const": "0" }
      ]
    },
    "accountNumber": { "type": "string", "minLength": 1 },
    "operationType": { "type": "string" },
    "cashFlowDirection": {
      "type": "string",
      "enum": ["INCOMING", "OUTGOING"]
    },
    "categorySource": {
      "type": "string",
      "enum": ["ACCOUNTING", "MANUAL"]
    },
    "markupItems": {
      "type": "array",
      "items": { "$ref": "#/$defs/SpecificItem" }
    }
  },
  "allOf": [
    {
      "if": { "properties": { "cashFlowDirection": { "const": "OUTGOING" } } },
      "then": {
        "required": ["drawDate", "payer"],
        "not": { "required": ["chargeDate"] }
      }
    },
    {
      "if": { "properties": { "cashFlowDirection": { "const": "INCOMING" } } },
      "then": {
        "required": ["chargeDate"],
        "not": { "required": ["drawDate"] }
      }
    },
    {
      "if": {
        "properties": { "currencyCode": { "not": { "const": "RUB" } } }
      },
      "then": {
        "required": ["exchangeRate", "foreignCurrencyAmount"]
      }
    }
  ],
  "$defs": {
    "OperationSide": {
      "type": "object",
      "required": ["name", "account", "bankName"],
      "properties": {
        "name": { "type": "string", "minLength": 1 },
        "inn": { "type": "string", "pattern": "^[0-9]{10,12}$" },
        "corAccount": { "type": "string" },
        "account": { "type": "string", "minLength": 1 },
        "bic": { "type": "string" },
        "kpp": { "type": "string" },
        "bankName": { "type": "string", "minLength": 1 }
      }
    },
    "SpecificItem": {
      "type": "object",
      "required": ["taxBaseCode", "taxBaseAmount"],
      "properties": {
        "taxBaseCode": {
          "type": "string",
          "enum": ["1", "2", "3", "4", "5"]
        },
        "categoryCode": { "type": "string" },
        "foreignCurrencyAmount": { "type": "number" },
        "taxBaseAmount": { "type": "number", "minimum": 0 }
      }
    }
  }
}
```

---

## Критические бизнес-правила

### 1. Положительная сумма

**Никогда не отправляйте отрицательную сумму в поле `amount`!**

В API ExampleBank сумма для списаний (дебетовых операций) приходит с **отрицательным знаком**. В OPERATION всегда должна быть **положительная** сумма:

```java
BigDecimal positiveAmount = Math.abs(apiResponse.getAmount());
```

### 2. ИНН из токена

**Никогда не пытайтесь извлечь ИНН налогоплательщика из данных операции!**

ИНН всегда берётся из авторизационного контекста (JWT-токен):

```java
String taxpayerInn = jwtToken.getClaim("inn");
```

### 3. СБП-платежи

Для операций Системы быстрых платежей логика маппинга отличается:

- Если `sbpFpMessageId != null`:
  - Имя получателя = `corrBrandName`
  - Банк получателя = `corrBankName`
  - Назначение платежа = `sbpComment`

### 4. Разметка по умолчанию

Если банк не предоставляет разметку:

- Система должна самостоятельно сгенерировать разметку на основе правил категоризации
- Отправить с `categorySource = "ACCOUNTING"`

---

## Полезные ссылки

- [kafka-mapping-rules.md](./kafka-mapping-rules.md) — Детальные правила маппинга
- [rules.csv](./rules.csv) — Правила категоризации
- [categorize-rules/](../categorize-rules/) — Тестовые кейсы правил

---

**Конец документа**