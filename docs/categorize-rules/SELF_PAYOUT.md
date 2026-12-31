# SELF_PAYOUT — Самовыплата (перевод между своими счетами)

## 📋 Метаданные
- **Приоритет:** 3
- **Объект налогообложения:** 5 — Не налоговая база
- **Статус:** Активно
- **Связанные задачи Jira:** PKAUSN-1185
- **Дата создания:** 2026-03-18
- **Дата обновления:** 2026-04-02

## 📖 Описание
Операция перевода между своими счетами. Определяется по трём критериям:
1. **Направление:** только OUTGOING
2. **Идентичность:** ИНН плательщика == ИНН получателя, ИЛИ оба ИНН пустые и имена совпадают (без учёта регистра)
3. **Назначение платежа:** содержит одно из 30+ ключевых слов о самопереводах
4. **Исключения:** НЕ содержит «возврат» и НЕ содержит «оплата»


---

## 🧪 Проверка через БД

**Скрипт проверки:**
`ash
python scripts/kafka/check_categorizer_result.py \
    --operation-id SELF_PAYOUT-P1- \
    --expected-rule SELF_PAYOUT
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
cashFlowDirection.name == 'OUTGOING'
and payer != null and recipient != null
and paymentPurpose != null
and (
  (payer.inn != null and recipient.inn != null and payer.inn == recipient.inn)
  or (
    (payer.inn == null or payer.inn.trim() == '')
    and (recipient.inn == null or recipient.inn.trim() == '')
    and payer.name != null and recipient.name != null
    and payer.name.trim().toLowerCase() == recipient.name.trim().toLowerCase()
  )
)
and (
  paymentPurpose.toLowerCase().contains('между своими')
  or paymentPurpose.toLowerCase().contains('между собствен')
  or paymentPurpose.toLowerCase().contains('перевод своих')
  or paymentPurpose.toLowerCase().contains('перевод собств')
  or paymentPurpose.toLowerCase().contains('перечисление собств')
  or paymentPurpose.toLowerCase().contains('перемещение собств')
  or paymentPurpose.toLowerCase().contains('перевод личн')
  or paymentPurpose.toLowerCase().contains('личные нужды')
  or paymentPurpose.toLowerCase().contains('личные цели')
  or paymentPurpose.toLowerCase().contains('пополнение личн')
  or paymentPurpose.toLowerCase().contains('пополнение своего')
  or paymentPurpose.toLowerCase().contains('личные средства')
  or paymentPurpose.toLowerCase().contains('между счетами')
  or paymentPurpose.toLowerCase().contains('между личн')
  or paymentPurpose.toLowerCase().contains('на личный счет')
  or paymentPurpose.toLowerCase().contains('на личный счёт')
  or paymentPurpose.toLowerCase().contains('личную карту')
  or paymentPurpose.toLowerCase().contains('между расчетными счетами')
  or paymentPurpose.toLowerCase().contains('между расчётными счетами')
  or paymentPurpose.toLowerCase().contains('в пределах одного юридического лица')
  or paymentPurpose.toLowerCase().contains('в пределах организации')
  or paymentPurpose.toLowerCase().contains('на собственный счет')
  or paymentPurpose.toLowerCase().contains('на собственный счёт')
  or paymentPurpose.toLowerCase().contains('с одного расчетного счета организации на другой')
  or paymentPurpose.toLowerCase().contains('с одного расчётного счета организации на другой')
  or paymentPurpose.toLowerCase().contains('одного счета на другой')
  or paymentPurpose.toLowerCase().contains('одного счёта на другой')
  or paymentPurpose.toLowerCase().contains('на другой счет')
  or paymentPurpose.toLowerCase().contains('на другой счёт')
  or paymentPurpose.toLowerCase().contains('на свои счета')
  or paymentPurpose.toLowerCase().contains('на свои счёта')
  or paymentPurpose.toLowerCase().contains('на другой расчетный счет')
  or paymentPurpose.toLowerCase().contains('на другой расчётный счёт')
  or paymentPurpose.toLowerCase().contains('на другой р/с')
  or paymentPurpose.toLowerCase().contains('на свой')
  or paymentPurpose.toLowerCase().contains('на свою')
  or paymentPurpose.toLowerCase().contains('собств')
  or paymentPurpose.toLowerCase().contains('себе')
  or paymentPurpose.toLowerCase().contains('доход от предпринимательской деятельности')
)
and !paymentPurpose.toLowerCase().contains('возврат')
and !paymentPurpose.toLowerCase().contains('оплата')
```

**Разметка:**
- `amount` → `taxBaseCode: 5` (Не налоговая база)
- `foreignCurrencyAmount` → `foreignCurrencyAmount` (если есть)

## 🧪 Примеры тест-кейсов

### Позитивные кейсы

#### Кейс P1: ИНН совпадают, «между своими»
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "id": "operation-trace-id-p1",
  "body": {
    "operationId": "operation-id-p1",
    "operationIdempotencyKey": "SELF_PAYOUT-P1-001",
    "operationDocId": "SELF_PAYOUT-P1-001",
    "inn": "900000000031",
    "amount": 50000.0,
    "cashFlowDirection": "OUTGOING",
    "payer": {"inn": "900000000031", "name": "ИП Тестовый Пользователь 05"},
    "recipient": {"inn": "900000000031", "name": "ИП Тестовый Пользователь 05"},
    "paymentPurpose": "Перевод между своими счетами"
  }
}
```
ibe-coder
**Ожидаемый результат:**
```json
{
  "type": "CATEGORIZED_OPERATION",
  "body": {
    "operationTraceId": "P1-001",
    "markupItems": [{"taxBaseCode": "5", "taxBaseAmount": 50000.0}],
    "statusCode": "SUCCESS"
ibe-coder
  }
}
```

#### Кейс P2: ЮЛ, «между расчетными счетами»
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {

    "operationId": "operation-id-p2-001",
    "operationIdempotencyKey": "SELF_PAYOUT-P2-001",
    "operationDocId": "SELF_PAYOUT-P2-001",
    "inn": "9000000027",
    "amount": 250000.0,
    "cashFlowDirection": "OUTGOING",
    "payer": {"inn": "9000000027", "name": "ООО \"Отделенный страж\""},
    "recipient": {"inn": "9000000027", "name": "ООО \"Отделенный страж\""},
    "paymentPurpose": "Перевод между расчетными счетами организации"
  }
}
```
ibe-coder
**Ожидаемый результат:**
```json
{
  "type": "CATEGORIZED_OPERATION",
  "body": {
    "operationTraceId": "P2-001",
    "markupItems": [{"taxBaseCode": "5", "taxBaseAmount": 250000.0}],
    "statusCode": "SUCCESS"
ibe-coder
  }
}
```

#### Кейс P3: «на свой счет»
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {

    "operationId": "operation-id-p3-001",
    "operationIdempotencyKey": "SELF_PAYOUT-P3-001",
    "operationDocId": "SELF_PAYOUT-P3-001",
    "inn": "900000000031",
    "amount": 25000.0,
    "cashFlowDirection": "OUTGOING",
    "payer": {"inn": "900000000031"},
    "recipient": {"inn": "900000000031"},
    "paymentPurpose": "Перевод на свой счет в другом банке"
  }
}
```
ibe-coder
**Ожидаемый результат:**
```json
{
  "type": "CATEGORIZED_OPERATION",
  "body": {
    "operationTraceId": "P3-001",
    "markupItems": [{"taxBaseCode": "5", "taxBaseAmount": 25000.0}],
    "statusCode": "SUCCESS"
ibe-coder
  }
}
```

#### Кейс P4: «личные нужды»
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {

    "operationId": "operation-id-p4-001",
    "operationIdempotencyKey": "SELF_PAYOUT-P4-001",
    "operationDocId": "SELF_PAYOUT-P4-001",
    "inn": "900000000031",
    "amount": 75000.0,
    "cashFlowDirection": "OUTGOING",
    "payer": {"inn": "900000000031"},
    "recipient": {"inn": "900000000031"},
    "paymentPurpose": "Перевод на личные нужды"
  }
}
```
ibe-coder
**Ожидаемый результат:**
```json
{
  "type": "CATEGORIZED_OPERATION",
  "body": {
    "operationTraceId": "P4-001",
    "markupItems": [{"taxBaseCode": "5", "taxBaseAmount": 75000.0}],
    "statusCode": "SUCCESS"
ibe-coder
  }
}
```

#### Кейс P5: «личные средства»
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {

    "operationId": "operation-id-p5-001",
    "operationIdempotencyKey": "SELF_PAYOUT-P5-001",
    "operationDocId": "SELF_PAYOUT-P5-001",
    "inn": "900000000031",
    "amount": 15000.0,
    "cashFlowDirection": "OUTGOING",
    "payer": {"inn": "900000000031"},
    "recipient": {"inn": "900000000031"},
    "paymentPurpose": "Перечисление личные средства ИП"
  }
}
```
ibe-coder
**Ожидаемый результат:**
```json
{
  "type": "CATEGORIZED_OPERATION",
  "body": {
    "operationTraceId": "P5-001",
    "markupItems": [{"taxBaseCode": "5", "taxBaseAmount": 15000.0}],
    "statusCode": "SUCCESS"
ibe-coder
  }
}
```

#### Кейс P6: «на собственный счёт»
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {

    "operationId": "operation-id-p6-001",
    "operationIdempotencyKey": "SELF_PAYOUT-P6-001",
    "operationDocId": "SELF_PAYOUT-P6-001",
    "inn": "900000000031",
    "amount": 200000.0,
    "cashFlowDirection": "OUTGOING",
    "payer": {"inn": "900000000031"},
    "recipient": {"inn": "900000000031"},
    "paymentPurpose": "Перевод на собственный счёт в другом банке"
  }
}
```
ibe-coder
**Ожидаемый результат:**
```json
{
  "type": "CATEGORIZED_OPERATION",
  "body": {
    "operationTraceId": "P6-001",
    "markupItems": [{"taxBaseCode": "5", "taxBaseAmount": 200000.0}],
    "statusCode": "SUCCESS"
ibe-coder
  }
}
```

#### Кейс P7: «доход от предпринимательской деятельности»
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {

    "operationId": "operation-id-p7-001",
    "operationIdempotencyKey": "SELF_PAYOUT-P7-001",
    "operationDocId": "SELF_PAYOUT-P7-001",
    "inn": "900000000031",
    "amount": 120000.0,
    "cashFlowDirection": "OUTGOING",
    "payer": {"inn": "900000000031"},
    "recipient": {"inn": "900000000031"},
    "paymentPurpose": "Доход от предпринимательской деятельности"
  }
}
```
ibe-coder
**Ожидаемый результат:**
```json
{
  "type": "CATEGORIZED_OPERATION",
  "body": {
    "operationTraceId": "P7-001",
    "markupItems": [{"taxBaseCode": "5", "taxBaseAmount": 120000.0}],
    "statusCode": "SUCCESS"
ibe-coder
  }
}
```

#### Кейс P8: Name match — оба ИНН null
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {

    "operationId": "operation-id-p8-001",
    "operationIdempotencyKey": "SELF_PAYOUT-P8-001",
    "operationDocId": "SELF_PAYOUT-P8-001",
    "inn": "900000000031",
    "amount": 30000.0,
    "cashFlowDirection": "OUTGOING",
    "payer": {"inn": null, "name": "ИП Тестовый Пользователь 05"},
    "recipient": {"inn": null, "name": "ИП Тестовый Пользователь 05"},
    "paymentPurpose": "Перевод себе на карту"
  }
}
```
ibe-coder
**Ожидаемый результат:**
```json
{
  "type": "CATEGORIZED_OPERATION",
  "body": {
    "operationTraceId": "P8-001",
    "markupItems": [{"taxBaseCode": "5", "taxBaseAmount": 30000.0}],
    "statusCode": "SUCCESS"
ibe-coder
  }
}
```

#### Кейс P9: «на другой р/с»
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {

    "operationId": "operation-id-p9-001",
    "operationIdempotencyKey": "SELF_PAYOUT-P9-001",
    "operationDocId": "SELF_PAYOUT-P9-001",
    "inn": "900000000031",
    "amount": 45000.0,
    "cashFlowDirection": "OUTGOING",
    "payer": {"inn": "900000000031"},
    "recipient": {"inn": "900000000031"},
    "paymentPurpose": "Перевод на другой р/с"
  }
}
```
ibe-coder
**Ожидаемый результат:**
```json
{
  "type": "CATEGORIZED_OPERATION",
  "body": {
    "operationTraceId": "P9-001",
    "markupItems": [{"taxBaseCode": "5", "taxBaseAmount": 45000.0}],
    "statusCode": "SUCCESS"
ibe-coder
  }
}
```

#### Кейс P10: «в пределах организации» (ЮЛ)
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {

    "operationId": "operation-id-p10-001",
    "operationIdempotencyKey": "SELF_PAYOUT-P10-001",
    "operationDocId": "SELF_PAYOUT-P10-001",
    "inn": "9000000027",
    "amount": 500000.0,
    "cashFlowDirection": "OUTGOING",
    "payer": {"inn": "9000000027", "name": "ООО \"Отделенный страж\""},
    "recipient": {"inn": "9000000027", "name": "ООО \"Отделенный страж\""},
    "paymentPurpose": "Перемещение средств в пределах организации"
  }
}
```
ibe-coder
**Ожидаемый результат:**
```json
{
  "type": "CATEGORIZED_OPERATION",
  "body": {
    "operationTraceId": "P10-001",
    "markupItems": [{"taxBaseCode": "5", "taxBaseAmount": 500000.0}],
    "statusCode": "SUCCESS"
ibe-coder
  }
}
```

### Негативные кейсы

#### Кейс N1: ИНН совпадают, нет ключевых слов
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {

    "operationId": "operation-id-n1-001",
    "operationIdempotencyKey": "SELF_PAYOUT-N1-001",
    "operationDocId": "SELF_PAYOUT-N1-001",
    "inn": "900000000031",
    "amount": 30000.0,
    "cashFlowDirection": "OUTGOING",
    "payer": {"inn": "900000000031"},
    "recipient": {"inn": "900000000031"},
    "paymentPurpose": "Перевод средств по договору"
  }
}
```
**Ожидаемый результат:** Правило не применяется (нет ключевых слов self-payout)

#### Кейс N2: ИНН совпадают, содержит «возврат»
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {

    "operationId": "operation-id-n2-001",
    "operationIdempotencyKey": "SELF_PAYOUT-N2-001",
    "operationDocId": "SELF_PAYOUT-N2-001",
    "inn": "900000000031",
    "amount": 30000.0,
    "cashFlowDirection": "OUTGOING",
    "payer": {"inn": "900000000031"},
    "recipient": {"inn": "900000000031"},
    "paymentPurpose": "возврат между своими счетами"
  }
}
```
**Ожидаемый результат:** Правило не применяется (исключение «возврат»)

#### Кейс N3: ИНН совпадают, содержит «оплата»
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {

    "operationId": "operation-id-n3-001",
    "operationIdempotencyKey": "SELF_PAYOUT-N3-001",
    "operationDocId": "SELF_PAYOUT-N3-001",
    "inn": "900000000031",
    "amount": 30000.0,
    "cashFlowDirection": "OUTGOING",
    "payer": {"inn": "900000000031"},
    "recipient": {"inn": "900000000031"},
    "paymentPurpose": "оплата между своими счетами"
  }
}
```
**Ожидаемый результат:** Правило не применяется (исключение «оплата»)

#### Кейс N4: Разные ИНН
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {

    "operationId": "operation-id-n4-001",
    "operationIdempotencyKey": "SELF_PAYOUT-N4-001",
    "operationDocId": "SELF_PAYOUT-N4-001",
    "inn": "900000000031",
    "amount": 30000.0,
    "cashFlowDirection": "OUTGOING",
    "payer": {"inn": "900000000031"},
    "recipient": {"inn": "9000000027"},
    "paymentPurpose": "Перевод между своими счетами"
  }
}
```
**Ожидаемый результат:** Правило не применяется (ИНН не совпадают)

#### Кейс N5: INCOMING направление
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {

    "operationId": "operation-id-n5-001",
    "operationIdempotencyKey": "SELF_PAYOUT-N5-001",
    "operationDocId": "SELF_PAYOUT-N5-001",
    "inn": "900000000031",
    "amount": 30000.0,
    "cashFlowDirection": "INCOMING",
    "payer": {"inn": "900000000031"},
    "recipient": {"inn": "900000000031"},
    "paymentPurpose": "Перевод между своими счетами"
  }
}
```
**Ожидаемый результат:** Правило не применяется (направление INCOMING)

#### Кейс N6: payer = null
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {

    "operationId": "operation-id-n6-001",
    "operationIdempotencyKey": "SELF_PAYOUT-N6-001",
    "operationDocId": "SELF_PAYOUT-N6-001",
    "inn": "900000000031",
    "amount": 30000.0,
    "cashFlowDirection": "OUTGOING",
    "payer": null,
    "recipient": {"inn": "900000000031"},
    "paymentPurpose": "Перевод между своими счетами"
  }
}
```
**Ожидаемый результат:** Правило не применяется (payer отсутствует)

#### Кейс N7: paymentPurpose = null
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {

    "operationId": "operation-id-n7-001",
    "operationIdempotencyKey": "SELF_PAYOUT-N7-001",
    "operationDocId": "SELF_PAYOUT-N7-001",
    "inn": "900000000031",
    "amount": 30000.0,
    "cashFlowDirection": "OUTGOING",
    "payer": {"inn": "900000000031"},
    "recipient": {"inn": "900000000031"},
    "paymentPurpose": null
  }
}
```
**Ожидаемый результат:** Правило не применяется (paymentPurpose отсутствует)

#### Кейс N8: Оба ИНН null, имена РАЗНЫЕ
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {

    "operationId": "operation-id-n8-001",
    "operationIdempotencyKey": "SELF_PAYOUT-N8-001",
    "operationDocId": "SELF_PAYOUT-N8-001",
    "inn": "900000000031",
    "amount": 30000.0,
    "cashFlowDirection": "OUTGOING",
    "payer": {"inn": null, "name": "ИП ИВАНОВ"},
    "recipient": {"inn": null, "name": "ИП ПЕТРОВ"},
    "paymentPurpose": "Перевод себе"
  }
}
```
**Ожидаемый результат:** Правило не применяется (имена не совпадают)

#### Кейс N9: Один ИНН null, другой заполнен
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {

    "operationId": "operation-id-n9-001",
    "operationIdempotencyKey": "SELF_PAYOUT-N9-001",
    "operationDocId": "SELF_PAYOUT-N9-001",
    "inn": "900000000031",
    "amount": 30000.0,
    "cashFlowDirection": "OUTGOING",
    "payer": {"inn": "900000000031"},
    "recipient": {"inn": null, "name": "ИП ИВАНОВ"},
    "paymentPurpose": "Перевод между своими"
  }
}
```
**Ожидаемый результат:** Правило не применяется (identity mismatch)

#### Кейс N10: Пример Хлынова — ИНН совпадают, расход без ключевых слов
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {

    "operationId": "operation-id-n10-001",
    "operationIdempotencyKey": "SELF_PAYOUT-N10-001",
    "operationDocId": "SELF_PAYOUT-N10-001",
    "inn": "900000000031",
    "amount": 30000.0,
    "cashFlowDirection": "OUTGOING",
    "payer": {"inn": "900000000031"},
    "recipient": {"inn": "900000000031"},
    "paymentPurpose": "Расход по договору"
  }
}
```
**Ожидаемый результат:** Правило не применяется (нет ключевых слов self-payout)

### Граничные кейсы

#### Кейс B1: Минимальная сумма
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {

    "operationId": "operation-id-b1-001",
    "operationIdempotencyKey": "SELF_PAYOUT-B1-001",
    "operationDocId": "SELF_PAYOUT-B1-001",
    "inn": "900000000031",
    "amount": 0.01,
    "cashFlowDirection": "OUTGOING",
    "payer": {"inn": "900000000031"},
    "recipient": {"inn": "900000000031"},
    "paymentPurpose": "Перевод между своими"
  }
}
```
**Ожидаемый результат:** taxBaseCode: 5

#### Кейс B2: Максимальная сумма
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {

    "operationId": "operation-id-b2-001",
    "operationIdempotencyKey": "SELF_PAYOUT-B2-001",
    "operationDocId": "SELF_PAYOUT-B2-001",
    "inn": "900000000031",
    "amount": 9999999.99,
    "cashFlowDirection": "OUTGOING",
    "payer": {"inn": "900000000031"},
    "recipient": {"inn": "900000000031"},
    "paymentPurpose": "Перевод между своими"
  }
}
```
**Ожидаемый результат:** taxBaseCode: 5

#### Кейс B3: «собств» — короткий keyword
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {

    "operationId": "operation-id-b3-001",
    "operationIdempotencyKey": "SELF_PAYOUT-B3-001",
    "operationDocId": "SELF_PAYOUT-B3-001",
    "inn": "900000000031",
    "amount": 50000.0,
    "cashFlowDirection": "OUTGOING",
    "payer": {"inn": "900000000031"},
    "recipient": {"inn": "900000000031"},
    "paymentPurpose": "Перевод собств"
  }
}
```
**Ожидаемый результат:** taxBaseCode: 5

#### Кейс B4: «себе» — короткий keyword
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {

    "operationId": "operation-id-b4-001",
    "operationIdempotencyKey": "SELF_PAYOUT-B4-001",
    "operationDocId": "SELF_PAYOUT-B4-001",
    "inn": "900000000031",
    "amount": 50000.0,
    "cashFlowDirection": "OUTGOING",
    "payer": {"inn": "900000000031"},
    "recipient": {"inn": "900000000031"},
    "paymentPurpose": "Перевод себе"
  }
}
```
**Ожидаемый результат:** taxBaseCode: 5

#### Кейс B5: Иностранная валюта
**Входные данные:**
ibe-coder
```json
{
  "type": "OPERATION",
  "body": {

    "operationId": "operation-id-b5-001",
    "operationIdempotencyKey": "SELF_PAYOUT-B5-001",
    "operationDocId": "SELF_PAYOUT-B5-001",
    "inn": "900000000031",
    "amount": 1000.0,
    "currencyCode": "USD",
    "foreignCurrencyAmount": 1000.0,
    "cashFlowDirection": "OUTGOING",
    "payer": {"inn": "900000000031"},
    "recipient": {"inn": "900000000031"},
    "paymentPurpose": "Перевод между своими"
  }
}
```
**Ожидаемый результат:** taxBaseCode: 5, foreignCurrencyAmount: 1000.0

### Сводная таблица кейсов
| Тип | Кейс | Описание | Статус |
|-----|------|----------|--------|
| Позитивный | P1 | ИНН совпадают, «между своими» | ✅ |
| Позитивный | P2 | ЮЛ, «между расчетными счетами» | ✅ |
| Позитивный | P3 | «на свой счет» | ✅ |
| Позитивный | P4 | «личные нужды» | ✅ |
| Позитивный | P5 | «личные средства» | ✅ |
| Позитивный | P6 | «на собственный счёт» | ✅ |
| Позитивный | P7 | «доход от предпринимательской деятельности» | ✅ |
| Позитивный | P8 | Name match: оба ИНН null | ✅ |
| Позитивный | P9 | «на другой р/с» | ✅ |
| Позитивный | P10 | «в пределах организации» (ЮЛ) | ✅ |
| Негативный | N1 | ИНН совпадают, нет ключевых слов | ✅ |
| Негативный | N2 | ИНН совпадают, содержит «возврат» | ✅ |
| Негативный | N3 | ИНН совпадают, содержит «оплата» | ✅ |
| Негативный | N4 | Разные ИНН | ✅ |
| Негативный | N5 | INCOMING направление | ✅ |
| Негативный | N6 | payer = null | ✅ |
| Негативный | N7 | paymentPurpose = null | ✅ |
| Негативный | N8 | Оба ИНН null, имена РАЗНЫЕ | ✅ |
| Негативный | N9 | Один ИНН null, другой заполнен | ✅ |
| Негативный | N10 | Пример Хлынова: расход без ключевых слов | ✅ |
| Граничный | B1 | Минимальная сумма (0.01) | ✅ |
| Граничный | B2 | Максимальная сумма (9999999.99) | ✅ |
| Граничный | B3 | «собств» — короткий keyword | ✅ |
| Граничный | B4 | «себе» — короткий keyword | ✅ |
| Граничный | B5 | Иностранная валюта | ✅ |

## 📝 История изменений
| Дата | Задача Jira | Изменение |
|------|-------------|-----------|
| 2026-03-23 | PKAUSN-1185 | Унифицирована структура файла, обновлены метаданные |
| 2026-03-19 | PKAUSN-1185 | Добавлены тестовые кейсы |
| 2026-03-18 | PKAUSN-1185 | Создан файл правила (Миграция V66) |

## ℹ️ Примечания
- **Раздел:** Базовые правила
- **Приоритет 3:** Высокий приоритет, применяется после специальных кодировок (приоритет 1-2)
- **Важно:** 30+ ключевых слов для идентификации self-payout операций
- **Исключения:** «возврат» и «оплата» исключают срабатывание правила
- **Name match:** При отсутствии ИНН сравниваются имена (trim + lowerCase)
ibe-coder
