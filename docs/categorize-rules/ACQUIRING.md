# ACQUIRING — Эквайринг

> ⚠️ **ПРАВИЛО ОТКЛЮЧЕНО** (enabled=false)
> 
> Правило неактивно. Требуется задача Jira для включения.

## 📋 Метаданные
- **Приоритет:** 1
- **Объект налогообложения:** 5 (Не налоговая база), 3 (Расход) — Выручка ННБ, комиссия — расход
- **Статус:** Неактивно (правило отключено)
- **Связанные задачи Jira:** [отключено]
- **Дата создания:** 2026-01-23
- **Дата обновления:** 2026-04-02

## 📖 Описание
Правило распознаёт зачисления от эквайринговой системы (оплата картой через POS-терминал). В назначении платежа ожидается строка с номером терминала в формате «терминал №XXXXXXXX». Правило формирует двойную разметку: выручку (taxBaseCode=5) и удержанную комиссию банка-эквайера (taxBaseCode=3). Правило в настоящее время **отключено** (enabled=false).


---

## 🧪 Проверка через БД

**Скрипт проверки:**
`ash
python scripts/kafka/check_categorizer_result.py \
    --operation-id ACQUIRING-P1- \
    --expected-rule ACQUIRING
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
cashFlowDirection.name == 'INCOMING' and paymentPurpose.toLowerCase().contains('терминал №')
```

**Разметка:**
- `parseAmount` → `taxBaseCode: 5` (сумма выручки через эквайринг)
- `parseCommission` → `taxBaseCode: 3` (комиссия эквайера)

Оба значения вычисляются через фасад `ruleExpressionFacade` (методы `parseAmount` и `parseCommission`), которые разбирают структурированное назначение платежа эквайринговых операций.

## 🧪 Примеры тест-кейсов

### Позитивные кейсы

#### Кейс P1: Стандартная выручка через терминал
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "inn": "900000000031",
    "amount": 15000.0,
    "cashFlowDirection": "INCOMING",
    "paymentPurpose": "Зачисление по эквайрингу Терминал №12345678 сумма 15450.00 комиссия 450.00 за 22.01.2026"

  },
    "id": "operation-trace-id-p1",
    "operationId": "operation-id-p1",
    "operationIdempotencyKey": "ACQUIRING-P1",
    "operationDocId": "ACQUIRING-P1"
}

**Ожидаемый результат:**
```json
{
  "type": "CATEGORIZED_OPERATION",
  "body": {
    "markupItems": [
      { "taxBaseCode": "5", "taxBaseAmount": 15450.00 },
      { "taxBaseCode": "3", "taxBaseAmount": 450.00 }
    ]

  }
}
```

#### Кейс P2: Терминал в нижнем регистре
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "inn": "900000000031",
    "amount": 5000.0,
    "cashFlowDirection": "INCOMING",
    "paymentPurpose": "терминал №87654321 выручка 5150.00 комиссия 150.00 за день 22.01.2026"

  },
    "id": "operation-trace-id-p2",
    "operationId": "operation-id-p2",
    "operationIdempotencyKey": "ACQUIRING-P2",
    "operationDocId": "ACQUIRING-P2"
}

**Ожидаемый результат:** taxBaseCode: 5 (выручка), taxBaseCode: 3 (комиссия)

#### Кейс P3: Несколько терминалов в одном сообщении
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "inn": "900000000031",
    "amount": 21000.0,
    "cashFlowDirection": "INCOMING",
    "paymentPurpose": "Выручка терминал №11111111 + терминал №22222222"

  },
    "id": "operation-trace-id-p3",
    "operationId": "operation-id-p3",
    "operationIdempotencyKey": "ACQUIRING-P3",
    "operationDocId": "ACQUIRING-P3"
}

**Ожидаемый результат:** taxBaseCode: 5

### Негативные кейсы

#### Кейс N1: INCOMING без «терминал №» в назначении
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "inn": "900000000031",
    "amount": 15000.0,
    "cashFlowDirection": "INCOMING",
    "paymentPurpose": "Обычный перевод средств без маркеров"

  },
    "id": "operation-trace-id-n1",
    "operationId": "operation-id-n1",
    "operationIdempotencyKey": "ACQUIRING-N1",
    "operationDocId": "ACQUIRING-N1"
}

**Ожидаемый результат:** Правило не применяется

#### Кейс N2: OUTGOING с «терминал №» в назначении
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "inn": "900000000031",
    "amount": 15000.0,
    "cashFlowDirection": "OUTGOING",
    "paymentPurpose": "Зачисление по эквайрингу Терминал №12345678 сумма 15450.00 комиссия 450.00 за 22.01.2026"

  },
    "id": "operation-trace-id-n2",
    "operationId": "operation-id-n2",
    "operationIdempotencyKey": "ACQUIRING-N2",
    "operationDocId": "ACQUIRING-N2"
}

**Ожидаемый результат:** Правило не применяется (неверное направление)

#### Кейс N3: INCOMING с «терминал» без «№»
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "inn": "900000000031",
    "amount": 15000.0,
    "cashFlowDirection": "INCOMING",
    "paymentPurpose": "Зачисление по эквайрингу Терминал без номера"

  },
    "id": "operation-trace-id-n3",
    "operationId": "operation-id-n3",
    "operationIdempotencyKey": "ACQUIRING-N3",
    "operationDocId": "ACQUIRING-N3"
}

**Ожидаемый результат:** Правило не применяется (подстрока «терминал №» не найдена)

#### Кейс N4: Правило отключено — любая операция
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "inn": "900000000031",
    "amount": 15000.0,
    "cashFlowDirection": "INCOMING",
    "paymentPurpose": "Зачисление по эквайрингу Терминал №12345678 сумма 15450.00 комиссия 450.00 за 22.01.2026"

  },
    "id": "operation-trace-id-p1",
    "operationId": "operation-id-p1",
    "operationIdempotencyKey": "ACQUIRING-P1",
    "operationDocId": "ACQUIRING-P1"
}

**Ожидаемый результат:** Правило не применяется (enabled=false)

### Граничные кейсы

#### Кейс B1: paymentPurpose содержит только «терминал №»
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "inn": "900000000031",
    "amount": 15000.0,
    "cashFlowDirection": "INCOMING",
    "paymentPurpose": "терминал №"

  },
    "id": "operation-trace-id-b1",
    "operationId": "operation-id-b1",
    "operationIdempotencyKey": "ACQUIRING-B1",
    "operationDocId": "ACQUIRING-B1"
}

**Ожидаемый результат:** parseAmount/parseCommission = 0 или ошибка парсинга

#### Кейс B2: Комиссия = 0 (безкомиссионный эквайринг)
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "inn": "900000000031",
    "amount": 15450.0,
    "cashFlowDirection": "INCOMING",
    "paymentPurpose": "Зачисление по эквайрингу Терминал №12345678 сумма 15450.00 комиссия 0.00 за 22.01.2026"

  },
    "id": "operation-trace-id-b2",
    "operationId": "operation-id-b2",
    "operationIdempotencyKey": "ACQUIRING-B2",
    "operationDocId": "ACQUIRING-B2"
}

**Ожидаемый результат:** taxBaseCode: 5 с полной суммой, taxBaseCode: 3 с 0

#### Кейс B3: Нестандартный формат суммы в назначении
**Входные данные:**
ibe-coder
{
  "type": "OPERATION",
  "body": {
    "inn": "900000000031",
    "amount": 15000.0,
    "cashFlowDirection": "INCOMING",
    "paymentPurpose": "Зачисление по эквайрингу Терминал №12345678 сумма 15450.00 комиссия 450.00 за 22.01.2026"

  },
    "id": "operation-trace-id-p1",
    "operationId": "operation-id-p1",
    "operationIdempotencyKey": "ACQUIRING-P1",
    "operationDocId": "ACQUIRING-P1"
}

**Ожидаемый результат:** parseAmount/parseCommission могут вернуть null — проверить поведение

### Сводная таблица кейсов
| Тип | Кейс | Описание | Статус |
|-----|------|----------|--------|
| Позитивный | P1 | Стандартная выручка через терминал | Заблокировано: правило отключено |
| Позитивный | P2 | Терминал в нижнем регистре | Заблокировано: правило отключено |
| Позитивный | P3 | Несколько терминалов в одном сообщении | Заблокировано: правило отключено |
| Негативный | N1 | INCOMING без «терминал №» | Заблокировано: правило отключено |
| Негативный | N2 | OUTGOING с «терминал №» | Заблокировано: правило отключено |
| Негативный | N3 | INCOMING с «терминал» без «№» | Заблокировано: правило отключено |
| Негативный | N4 | Правило отключено | Актуально для текущего enabled=false |
| Граничный | B1 | paymentPurpose содержит только «терминал №» | Заблокировано: правило отключено |
| Граничный | B2 | Комиссия = 0 | Заблокировано: правило отключено |
| Граничный | B3 | Нестандартный формат суммы | Заблокировано: правило отключено |

## 📝 История изменений
| Дата | Задача Jira | Изменение |
|------|-------------|-----------|
| 2026-03-23 | — | Унифицирована структура файла, обновлены метаданные, помечен как НЕАКТИВНЫЙ |
| 2026-01-23 | — | Первоначальное создание файла |

## ℹ️ Примечания
- ⚠️ Правило **отключено** (enabled=false)
- Тестирование следует проводить только после включения правила или в специально настроенном окружении с форсированным применением
- Требуется задача Jira для включения правила
- Формат терминала: «терминал №XXXXXXXX» (8 символов)
ibe-coder
