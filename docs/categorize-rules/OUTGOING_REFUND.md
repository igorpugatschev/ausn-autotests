# OUTGOING_REFUND — Возврат расхода

> ⚠️ **ПРАВИЛО ОТКЛЮЧЕНО** (enabled=false)
>
> Правило OUTGOING_REFUND в настоящее время неактивно. Требуется задача Jira для включения.

## 📋 Метаданные
- **Приоритет:** 5
- **Объект налогообложения:** 2 (Возврат расхода)
- **Статус:** Неактивно (правило отключено)
- **Связанные задачи Jira:** Требуется задача для включения правила
- **Дата создания:** 2026-01-23
- **Дата обновления:** 2026-04-02

## 📖 Описание
Правило идентифицирует исходящий платёж как возврат ранее полученных средств (возврат расхода). Срабатывает при направлении операции OUTGOING и наличии слова «возврат» в назначении платежа в любом регистре. Правило в настоящее время **отключено** (`enabled=false`) и не применяется в продуктивной среде. Возвращённые суммы размечаются кодом налоговой базы 2.


---

## 🧪 Проверка через БД

**Скрипт проверки:**
`ash
python scripts/kafka/check_categorizer_result.py \
    --operation-id OUTGOING_REFUND-P1- \
    --expected-rule OUTGOING_REFUND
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
cashFlowDirection.name == 'OUTGOING' and paymentPurpose.toLowerCase().contains('возврат')
```

### Разметка
- `amount` → `taxBaseCode: 2` (Возврат расхода)
- `foreignComputation`: `foreignCurrencyAmount`

## 🧪 Примеры тест-кейсов

### Позитивные кейсы

#### Кейс P1: Стандартный возврат покупателю
**Входные данные:**
ibe-coder

{
  "type": "OPERATION",
  "body": {
    "id": "P1-001",
    "traceId": "900000000031_P1-001",
    "inn": "900000000031",
    "amount": 25000.0,
    "cashFlowDirection": "OUTGOING",
    "accountNumber": "40802810000870003498",
    "docNo": "OTR-001",
    "drawDate": "2026-01-23",
    "currencyCode": "RUB",
    "operationType": "17",
    "paymentPurpose": "Возврат средств покупателю по договору №55",
    "categorySource": "ACCOUNTING",
    "payer": {
      "name": "ИП Тестовый Пользователь 05",
      "inn": "900000000031",
      "account": "40802810000870003498",
      "bic": "044525225",
      "bankName": "ПАО СБЕРБАНК",
      "corAccount": "30101810400000000225"
    },
    "recipient": {
      "name": "ООО Вкусный ковер",
      "inn": "9000000025",
      "account": "40702810000000002002",
      "bic": "044525974",
      "bankName": "ПАО ВТБ",
      "corAccount": "30101810700000000974"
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
        "taxBaseCode": "2",
        "categoryCode": null,
        "taxBaseAmount": 25000.0,
        "foreignCurrencyAmount": null
      }
    ],
    "operationIdempotencyKey": "900000000031_P1-001",
    "operationDocId": "P1-001",
    "amount": 25000.0
  }
}

#### Кейс P2: Возврат в нижнем регистре
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "id": "P2-001",
    "traceId": "900000000031_P2-001",
    "inn": "900000000031",
    "amount": 8000.0,
    "cashFlowDirection": "OUTGOING",
    "paymentPurpose": "возврат оплаты по акту рекламации №3"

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
        "taxBaseCode": "2",
        "taxBaseAmount": 8000.0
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
    "amount": 35000.0,
    "cashFlowDirection": "OUTGOING",
    "paymentPurpose": "ВОЗВРАТ АВАНСА ПОКУПАТЕЛЮ"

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
        "taxBaseCode": "2",
        "taxBaseAmount": 35000.0
      }
    ]

  }
}
```

### Негативные кейсы

#### Кейс N1: OUTGOING без слова «возврат» в назначении
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "id": "N1-001",
    "inn": "900000000031",
    "amount": 25000.0,
    "cashFlowDirection": "OUTGOING",
    "paymentPurpose": "Обычный перевод средств без маркеров"

  }
}

**Ожидаемый результат:**
Правило **OUTGOING_REFUND** не срабатывает. Операция будет обработана другим правилом с более низким приоритетом.

#### Кейс N2: INCOMING с словом «возврат»
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "id": "N2-001",
    "inn": "900000000031",
    "amount": 25000.0,
    "cashFlowDirection": "INCOMING",
    "paymentPurpose": "Возврат средств покупателю по договору №55"

  }
}

**Ожидаемый результат:**
Правило **OUTGOING_REFUND** не срабатывает (неверное направление, сработает INCOMING_REFUND).

#### Кейс N3: Пустое назначение платежа
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {
    "id": "N3-001",
    "inn": "900000000031",
    "amount": 25000.0,
    "cashFlowDirection": "OUTGOING",
    "paymentPurpose": "}
}
```

**Ожидаемый результат:**
Правило **OUTGOING_REFUND** не срабатывает.

#### Кейс N4: Правило отключено — любая операция
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "id": "N4-001",
    "inn": "900000000031",
    "amount": 25000.0,
    "cashFlowDirection": "OUTGOING",
    "paymentPurpose": "Возврат средств покупателю по договору №55"

  }
}

**Ожидаемый результат:**
Правило **OUTGOING_REFUND** не срабатывает (enabled=false).

### Граничные кейсы

#### Кейс B1: paymentPurpose = «возврат» (только слово)
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "id": "B1-001",
    "inn": "900000000031",
    "amount": 25000.0,
    "cashFlowDirection": "OUTGOING",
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
        "taxBaseCode": "2",
        "taxBaseAmount": 25000.0
      }
    ]

  }
}
```

#### Кейс B2: Сумма = 0.01 (минимальная)
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "id": "B2-001",
    "inn": "900000000031",
    "amount": 0.01,
    "cashFlowDirection": "OUTGOING",
    "paymentPurpose": "Возврат средств покупателю"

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
        "taxBaseCode": "2",
        "taxBaseAmount": 0.01
      }
    ]

  }
}
```

#### Кейс B3: Сумма = 9999999.99 (максимальная)
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "id": "B3-001",
    "inn": "900000000031",
    "amount": 9999999.99,
    "cashFlowDirection": "OUTGOING",
    "paymentPurpose": "Возврат средств покупателю"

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
        "taxBaseCode": "2",
        "taxBaseAmount": 9999999.99
      }
    ]

  }
}
```

### Сводная таблица кейсов
| Тип | Кейс | Описание | Статус |
|-----|------|----------|--------|
| Позитивный | P1 | Стандартный возврат покупателю | ✅ |
| Позитивный | P2 | Возврат в нижнем регистре | ✅ |
| Позитивный | P3 | Возврат в верхнем регистре | ✅ |
| Негативный | N1 | OUTGOING без слова «возврат» | ✅ |
| Негативный | N2 | INCOMING с словом «возврат» | ✅ |
| Негативный | N3 | Пустое назначение платежа | ✅ |
| Негативный | N4 | Правило отключено | ✅ |
| Граничный | B1 | Только слово «возврат» | ✅ |
| Граничный | B2 | Минимальная сумма 0.01 | ✅ |
| Граничный | B3 | Максимальная сумма 9999999.99 | ✅ |

## 📝 История изменений
| Дата | Задача Jira | Изменение |
|------|-------------|-----------|
| 2026-03-23 | Требуется задача | Унифицирована структура файла, обновлены метаданные, помечено как НЕАКТИВНЫЙ |
| 2026-01-23 | — | Создан документ с тестовыми кейсами для правила OUTGOING_REFUND |

## ℹ️ Примечания
- Правило **отключено** (`enabled=false`)
- Требуется задача Jira для включения правила
- Тестирование следует проводить только после включения правила или в специально настроенном окружении с форсированным применением
ibe-coder
