# 🧪 Ручная проверка правила ACQUIRING_INCOMING_4_4_1_FNS

**Дата проверки:** 2026-04-02  
**Статус:** ✅ Требуется выполнение  
**Операция:** ACQUIRING_INCOMING_4_4_1-P1-1774849189521

---

## 📋 Сценарий проверки

### Шаг 1: Отправка сообщения в Kafka

**Топик:** `operation-categorizer.operation-in`

**Сообщение:**
```json
{
    "type": "OPERATION",
    "body": {
        "id": "ACQUIRING_INCOMING_4_4_1-P1-1774849189521",
        "traceId": "trace-acquiring-incoming-4-4-1-p1-1774849189521",
        "inn": "900000000031",
        "amount": 2400,
        "cashFlowDirection": "INCOMING",
        "accountNumber": "40802810000870003498",
        "docNo": "80001",
        "chargeDate": "2026-01-23",
        "currencyCode": "RUB",
        "operationType": "17",
        "paymentPurpose": "Возм по дог ТЭ-32633 от 19/12/23 за 02.03.26, опер.25шт, сумма 16030.00р, ком.410.37р в т.ч. НДС, терминал №123",
        "categorySource": "ACCOUNTING",
        "operationIdempotencyKey": "trace-acquiring-incoming-4-4-1-p1-1774849189521",
        "operationDocId": "ACQUIRING_INCOMING_4_4_1-P1-1774849189521"
    }
}
```

**Команда для отправки:**
```bash
python scripts/kafka/send_kafka_message.py \
    --topic operation-categorizer.operation-in \
    --file data/kafka_topics/ausn.acquiring-incoming-4-4-1.json
```

---

### Шаг 2: Проверка статуса в БД ausn-core

**Запрос:**
```sql
SELECT 
    id,
    inn,
    status,
    refusal_to_accept,
    created_at,
    updated_at,
    is_actual
FROM operations
WHERE id = 'ACQUIRING_INCOMING_4_4_1-P1-1774849189521'
ORDER BY created_at DESC
LIMIT 1;
```

**Ожидаемый статус:**
- ⏳ INIT — операция получена (сразу после отправки)
- 🔄 PROCESSING — операция в очереди на обработку
- ✅ FINISHED — операция обработана успешно
- ❌ ERROR — операция отклонена (смотреть `refusal_to_accept`)

**Автоматическая проверка:**
```bash
python scripts/kafka/check_categorizer_result.py \
    --operation-id ACQUIRING_INCOMING_4_4_1-P1-1774849189521 \
    --expected-rule ACQUIRING_INCOMING_4_4_1_FNS
```

---

### Шаг 3: Проверка правила в БД

**Запрос для получения данных операции:**
```sql
SELECT 
    id,
    inn,
    data->>'ruleName' AS rule_name,
    data->>'amount' AS amount,
    data->>'currencyCode' AS currency,
    data->'specifics'->0->>'operationTaxBaseCode' AS tax_base_code,
    data->'specifics'->0->>'operationCategory' AS operation_category,
    data->>'paymentPurpose' AS payment_purpose
FROM operations
WHERE id = 'ACQUIRING_INCOMING_4_4_1-P1-1774849189521';
```

**Ожидаемые значения:**
| Поле | Ожидаемое значение |
|------|-------------------|
| `ruleName` | `ACQUIRING_INCOMING_4_4_1_FNS` |
| `amount` | `2400` |
| `currencyCode` | `RUB` |
| `operationTaxBaseCode` | `5` (ННБ) |
| `operationCategory` | `null` (не определено) |

---

### Шаг 4: Проверка в топике operation-categorizer.operation-out

**Redpanda Console:** https://graylog.example.internal

**Навигация:**
1. Открыть Redpanda Console
2. Выбрать тоpic: `operation-categorizer.operation-out`
3. Найти сообщение по `operationTraceId`
4. Проверить `statusCode` и `markupItems`

**Ожидаемое сообщение:**
```json
{
    "type": "CATEGORIZED_OPERATION",
    "body": {
        "operationTraceId": "ACQUIRING_INCOMING_4_4_1-P1-1774849189521",
        "operationId": "trace-acquiring-incoming-4-4-1-p1-1774849189521",
        "statusCode": "OK",
        "categorySource": "ACCOUNTING",
        "markupItems": [
            {
                "taxBaseCode": "5",
                "taxBaseAmount": 2400
            }
        ],
        "operationIdempotencyKey": "trace-acquiring-incoming-4-4-1-p1-1774849189521",
        "operationDocId": "ACQUIRING_INCOMING_4_4_1-P1-1774849189521",
        "amount": 2400,
        "chargeDate": "2026-01-23"
    }
}
```

**Поля для проверки:**
- ✅ `statusCode` = `"OK"`
- ✅ `markupItems[0].taxBaseCode` = `"5"`
- ✅ `markupItems[0].taxBaseAmount` = `2400`

---

### Шаг 5: Проверка в топике ausn.operation-in

**Redpanda Console:** https://graylog.example.internal

**Топик:** `ausn.operation-in`

**Ожидаемое сообщение:**
```json
{
    "type": "AUSN_INT_OPERATION",
    "body": {
        "inn": "900000000031",
        "id": "ACQUIRING_INCOMING_4_4_1-P1-1774849189521",
        "traceId": "trace-acquiring-incoming-4-4-1-p1-1774849189521",
        "amount": 2400,
        "docNo": "80001",
        "currencyCode": "RUB",
        "chargeDate": "2026-01-23T00:00:00Z",
        "paymentPurpose": "Возм по дог ТЭ-32633 от 19/12/23 за 02.03.26, опер.25шт, сумма 16030.00р, ком.410.37р в т.ч. НДС, терминал №123",
        "accountNumber": "40802810000870003498",
        "operationType": "17",
        "categorySource": "ACCOUNTING",
        "markupItems": [
            {
                "taxBaseCode": "5",
                "taxBaseAmount": 2400
            }
        ],
        "ruleName": "ACQUIRING_INCOMING_4_4_1_FNS"
    }
}
```

**Поля для проверки:**
- ✅ `ruleName` = `"ACQUIRING_INCOMING_4_4_1_FNS"`
- ✅ `markupItems` совпадает с operation-categorizer.operation-out

---

## ✅ Чек-лист проверки

| Шаг | Проверка | Ожидаемый результат | Фактический | Статус |
|-----|----------|---------------------|-------------|--------|
| 1 | Сообщение отправлено | Успешно | | ⏳ |
| 2 | Статус в БД | FINISHED | | ⏳ |
| 3 | Правило в БД | ACQUIRING_INCOMING_4_4_1_FNS | | ⏳ |
| 4 | Код налоговой базы | 5 (ННБ) | | ⏳ |
| 5 | Сумма в БД | 2400 | | ⏳ |
| 6 | statusCode в operation-out | OK | | ⏳ |
| 7 | markupItems в operation-out | taxBaseCode=5, amount=2400 | | ⏳ |
| 8 | ruleName в ausn.operation-in | ACQUIRING_INCOMING_4_4_1_FNS | | ⏳ |

---

## 📝 Результаты проверки

**Проверку выполнил:** ________________  
**Дата выполнения:** ________________  

### Итоговый статус:

- [ ] ✅ PASS — все проверки пройдены
- [ ] ❌ FAIL — есть расхождения

### Комментарии:

```
_________________________________
_________________________________
_________________________________
```

---

## 🔗 Связанные документы

- [Правило ACQUIRING_INCOMING_4_4_1_FNS](../../docs/categorize-rules/ACQUIRING_INCOMING_4_4_1_FNS.md)
- [Инструкция по проверке категоризатора](README_CATEGORIZER_TESTS.md)
- [Скрипт проверки через БД](check_categorizer_result.py)

---

**Шаблон создан:** 2026-04-02  
**Последнее обновление:** 2026-04-02
