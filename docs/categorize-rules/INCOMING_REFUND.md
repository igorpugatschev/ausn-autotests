# INCOMING_REFUND — Возврат прихода

## 📋 Метаданные
- **Приоритет:** 5
- **Объект налогообложения:** 4 (Возврат прихода)
- **Статус:** Активно
- **Связанные задачи Jira:** Требуется уточнение (эпик PKAUSN-446)
- **Дата создания:** 2026-01-23
- **Дата обновления:** 2026-04-02

## 📖 Описание
Правило идентифицирует входящий платёж как возврат ранее уплаченных средств. Срабатывает при направлении операции INCOMING и наличии слова «возврат» в назначении платежа в любом регистре. Возвращённые суммы размечаются кодом налоговой базы 4, уменьшая доходы налогоплательщика.


---

## 🧪 Проверка через БД

**Скрипт проверки:**
`ash
python scripts/kafka/check_categorizer_result.py \
    --operation-id INCOMING_REFUND-P1- \
    --expected-rule INCOMING_REFUND
`

**Переменные окружения:**
`ash
export DB_HOST=127.0.0.1
export DB_PORT=5432
export DB_NAME=ausn-core
export DB_USER=ausn
export DB_PASSWORD=<password>
`

Подробнее: [Инструкция по проверке](../../scripts/kafka/README_CATEGORIZER_TESTS.md)


## 🎯 Условия срабатывания
ibe-coder
```
cashFlowDirection.name == 'INCOMING' and paymentPurpose.toLowerCase().contains('возврат')
```

### Разметка
- `amount` → `taxBaseCode: 4` (Возврат прихода)
- `foreignComputation`: `foreignCurrencyAmount`

## 🧪 Примеры тест-кейсов

### Позитивные кейсы

#### Кейс P1: Стандартный возврат от контрагента
**Входные данные:**
ibe-coder

{
  "type": "OPERATION",
  "body": {
    "id": "P1-001",
    "traceId": "900000000031_P1-001",
    "inn": "900000000031",
    "amount": 50000.0,
    "cashFlowDirection": "INCOMING",
    "accountNumber": "40802810000870003498",
    "docNo": "INR-001",
    "chargeDate": "2026-01-23",
    "currencyCode": "RUB",
    "operationType": "17",
    "paymentPurpose": "Возврат по договору №123 от 10.01.2026",
    "categorySource": "ACCOUNTING",
    "payer": {
      "name": "ООО Качественный конек",
      "inn": "9000000028",
      "account": "40702810000000001001",
      "bic": "044525225",
      "bankName": "ПАО СБЕРБАНК",
      "corAccount": "30101810400000000225"
    },
    "operationIdempotencyKey": "900000000031_P1-001",
    "operationDocId": "P1-001"
  }
}


**Ожидаемый результат:**
{
  "type": "CATEGORIZED_OPERATION",
  "body": {
    "operationTraceId": "P1-001",
    "operationId": "900000000031_P1-001",
    "statusCode": "SUCCESS",
    "statusMessage": null,
    "categorySource": "ACCOUNTING",
    "markupItems": [
      {
        "taxBaseCode": "4",
        "categoryCode": null,
        "taxBaseAmount": 50000.0,
        "foreignCurrencyAmount": null
      }
    ],
    "operationIdempotencyKey": "900000000031_P1-001",
    "operationDocId": "P1-001",
    "amount": 50000.0
  }
}

#### Кейс P2: Возврат в нижнем регистре
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "id": "P2-001",
    "inn": "900000000031",
    "amount": 12000.0,
    "cashFlowDirection": "INCOMING",
    "paymentPurpose": "возврат предоплаты по сч. 45 от 15.01.2026"

  }
}

**Ожидаемый результат:**
```json
{
  "type": "CATEGORIZED_OPERATION",
  "body": {
    "operationTraceId": "P2-001",
    "markupItems": [
      {
        "taxBaseCode": "4",
        "taxBaseAmount": 12000.0
      }
    ]

  }
}
```

#### Кейс P3: Возврат в верхнем регистре
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "id": "P3-001",
    "inn": "900000000031",
    "amount": 7500.50,
    "cashFlowDirection": "INCOMING",
    "paymentPurpose": "ВОЗВРАТ СРЕДСТВ ПО ДОГОВОРУ ПОСТАВКИ"

  }
}

**Ожидаемый результат:**
```json
{
  "type": "CATEGORIZED_OPERATION",
  "body": {
    "operationTraceId": "P3-001",
    "markupItems": [
      {
        "taxBaseCode": "4",
        "taxBaseAmount": 7500.50
      }
    ]

  }
}
```

#### Кейс P4: Возврат в смешанном регистре
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "id": "P4-001",
    "inn": "900000000031",
    "amount": 3000.0,
    "cashFlowDirection": "INCOMING",
    "paymentPurpose": "Частичный ВОЗВРАТ по акту сверки №7"

  }
}

**Ожидаемый результат:**
```json
{
  "type": "CATEGORIZED_OPERATION",
  "body": {
    "operationTraceId": "P4-001",
    "markupItems": [
      {
        "taxBaseCode": "4",
        "taxBaseAmount": 3000.0
      }
    ]

  }
}
```

### Негативные кейсы

#### Кейс N1: INCOMING без слова «возврат» в назначении
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "id": "N1-001",
    "inn": "900000000031",
    "amount": 50000.0,
    "cashFlowDirection": "INCOMING",
    "paymentPurpose": "Обычный перевод средств без маркеров"

  }
}

**Ожидаемый результат:**
Правило **INCOMING_REFUND** не срабатывает. Операция будет обработана другим правилом с более низким приоритетом.

#### Кейс N2: OUTGOING с словом «возврат»
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "id": "N2-001",
    "inn": "900000000031",
    "amount": 50000.0,
    "cashFlowDirection": "OUTGOING",
    "paymentPurpose": "Возврат по договору №123 от 10.01.2026"

  }
}

**Ожидаемый результат:**
Правило **INCOMING_REFUND** не срабатывает (неверное направление).

#### Кейс N3: Пустое назначение платежа
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {
    "id": "N3-001",
    "inn": "900000000031",
    "amount": 50000.0,
    "cashFlowDirection": "INCOMING",
    "paymentPurpose": "",
```

**Ожидаемый результат:**
Правило **INCOMING_REFUND** не срабатывает.

#### Кейс N4: Назначение содержит «возвратный» (однокоренное)
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "id": "N4-001",
    "inn": "900000000031",
    "amount": 50000.0,
    "cashFlowDirection": "INCOMING",
    "paymentPurpose": "Возвратный платёж по договору"

  }
}

**Ожидаемый результат:**
Проверить — содержит подстроку «возврат», правило может сработать.

### Граничные кейсы

#### Кейс B1: paymentPurpose = «возврат» (только слово)
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "id": "B1-001",
    "inn": "900000000031",
    "amount": 50000.0,
    "cashFlowDirection": "INCOMING",
    "paymentPurpose": "возврат"

  }
}

**Ожидаемый результат:**
```json
{
  "type": "CATEGORIZED_OPERATION",
  "body": {
    "operationTraceId": "B1-001",
    "markupItems": [
      {
        "taxBaseCode": "4",
        "taxBaseAmount": 50000.0
      }
    ]

  }
}
```

#### Кейс B2: Слово «возврат» в конце строки без пробела
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "id": "B2-001",
    "inn": "900000000031",
    "amount": 50000.0,
    "cashFlowDirection": "INCOMING",
    "paymentPurpose": "Платёж возврат"

  }
}

**Ожидаемый результат:**
```json
{
  "type": "CATEGORIZED_OPERATION",
  "body": {
    "operationTraceId": "B2-001",
    "markupItems": [
      {
        "taxBaseCode": "4",
        "taxBaseAmount": 50000.0
      }
    ]

  }
}
```

#### Кейс B3: Сумма = 0.01 (минимальная)
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "id": "B3-001",
    "inn": "900000000031",
    "amount": 0.01,
    "cashFlowDirection": "INCOMING",
    "paymentPurpose": "Возврат по договору"

  }
}

**Ожидаемый результат:**
```json
{
  "type": "CATEGORIZED_OPERATION",
  "body": {
    "operationTraceId": "B3-001",
    "markupItems": [
      {
        "taxBaseCode": "4",
        "taxBaseAmount": 0.01
      }
    ]

  }
}
```

#### Кейс B4: Сумма = 9999999.99 (максимальная)
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "id": "B4-001",
    "inn": "900000000031",
    "amount": 9999999.99,
    "cashFlowDirection": "INCOMING",
    "paymentPurpose": "Возврат по договору"

  }
}

**Ожидаемый результат:**
```json
{
  "type": "CATEGORIZED_OPERATION",
  "body": {
    "operationTraceId": "B4-001",
    "markupItems": [
      {
        "taxBaseCode": "4",
        "taxBaseAmount": 9999999.99
      }
    ]

  }
}
```

### Сводная таблица кейсов
| Тип | Кейс | Описание | Статус |
|-----|------|----------|--------|
| Позитивный | P1 | Стандартный возврат от контрагента | ✅ |
| Позитивный | P2 | Возврат в нижнем регистре | ✅ |
| Позитивный | P3 | Возврат в верхнем регистре | ✅ |
| Позитивный | P4 | Возврат в смешанном регистре | ✅ |
| Негативный | N1 | INCOMING без слова «возврат» | ✅ |
| Негативный | N2 | OUTGOING с словом «возврат» | ✅ |
| Негативный | N3 | Пустое назначение платежа | ✅ |
| Негативный | N4 | Возвратный (однокоренное) | ✅ |
| Граничный | B1 | Только слово «возврат» | ✅ |
| Граничный | B2 | Слово в конце строки | ✅ |
| Граничный | B3 | Минимальная сумма 0.01 | ✅ |
| Граничный | B4 | Максимальная сумма 9999999.99 | ✅ |

## 📝 История изменений
| Дата | Задача Jira | Изменение |
|------|-------------|-----------|
| 2026-03-23 | Требуется уточнение (эпик PKAUSN-446) | Унифицирована структура файла, обновлены метаданные |
| 2026-01-23 | — | Создан документ с тестовыми кейсами для правила INCOMING_REFUND |

## ℹ️ Примечания
- Эпик: PKAUSN-446
- Требуется уточнение связанных задач Jira
ibe-coder
