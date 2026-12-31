# Тест-кейсы UC-7: Отмена операций (Operation Cancel)

**Use Case:** UC-7  
**Kafka-топики:** `ausn.operations-cancel-in` → `ausn.operations-cancel-out`  
**Unit-тест:** `OperationCancelConsumerTest.should process operation cancel message`  
**Всего тестов:** 5

---

## 📊 Сводная таблица

| ID | Название | Тип | Сценарий | Статус |
|----|----------|-----|----------|--------|
| [TC-OC-01](#tc-oc-01-успешная-отмена-операций) | Успешная отмена операций | Positive | 3 документа | ✅ |
| [TC-OC-02](#tc-oc-02-invalid-json) | Invalid JSON | Negative | Ошибка парсинга | ✅ |
| [TC-OC-03](#tc-oc-03-отсутствуют-documentids) | Отсутствуют documentIds | Negative | Поле отсутствует | ✅ |
| [TC-OC-04](#tc-oc-04-отсутствует-inn) | Отсутствует INN | Negative | Поле отсутствует | ✅ |
| [TC-OC-05](#tc-oc-05-отсутствует-messageid) | Отсутствует MessageID | Negative | Поле отсутствует | ✅ |

---

## TC-OC-01: Успешная отмена операций

**Тип:** Positive  
**Сценарий:** Отмена 3-х операций по ID

### Предусловия

1. Операции существуют в системе
2. Операции не были ранее отменены

### Шаги

1. Отправить `OPERATION_TO_CANCEL` в `ausn.operations-cancel-in`
2. ausn-core валидирует запрос
3. ausn-core отправляет `OPERATION_CANCEL_ACCEPTANCE` для каждого документа

### Ожидаемый результат

**Входящее сообщение:**
```json
{
  "type": "OPERATION_TO_CANCEL",
  "body": {
    "inn": "TEST_INN_1",
    "documentIds": ["docId1", "docId2", "docId3"]
  }
}
```

**Исходящее сообщение (3 шт):**
```json
{
  "type": "OPERATION_CANCEL_ACCEPTANCE",
  "body": {
    "operationId": "docId1",
    "delivered": true,
    "reason": null,
    "messageId": "48fb1fa2-9b7e-4a4e-a702-8d44bfcfa111"
  }
}
```

**Критерии PASS:**
- ✅ Отправлено 3 сообщения в `ausn.operations-cancel-out`
- ✅ `delivered` = true для всех
- ✅ `reason` = null
- ✅ `operationId` совпадает с запрошенными

---

## TC-OC-02: Invalid JSON

**Тип:** Negative  
**Сценарий:** Невалидный JSON

### Ожидаемый результат

**Исходящее сообщение:**
```json
{
  "type": "OPERATION_CANCEL_ACCEPTANCE",
  "body": {
    "operationId": "unknown",
    "delivered": false,
    "reason": {
      "code": "INVALID_JSON",
      "description": "Invalid JSON"
    }
  }
}
```

**Критерии PASS:**
- ✅ `delivered` = false
- ✅ `reason.code` = INVALID_JSON

---

## TC-OC-03: Отсутствуют documentIds

**Тип:** Negative  
**Сценарий:** Поле documentIds отсутствует

### Ожидаемый результат

**Исходящее сообщение:**
```json
{
  "type": "OPERATION_CANCEL_ACCEPTANCE",
  "body": {
    "operationId": "unknown",
    "delivered": false,
    "reason": null
  }
}
```

**Критерии PASS:**
- ✅ `operationId` = "unknown"
- ✅ `delivered` = false

---

## TC-OC-04: Отсутствует INN

**Тип:** Negative  
**Сценарий:** Поле inn отсутствует

### Ожидаемый результат

**Исходящее сообщение:**
```json
{
  "type": "OPERATION_CANCEL_ACCEPTANCE",
  "body": {
    "operationId": "unknown",
    "delivered": false,
    "reason": null
  }
}
```

**Критерии PASS:**
- ✅ `operationId` = "unknown"
- ✅ `delivered` = false

---

## TC-OC-05: Отсутствует MessageID

**Тип:** Negative  
**Сценарий:** Поле messageId отсутствует в метаданных

### Ожидаемый результат

**Исходящее сообщение:**
```json
{
  "type": "OPERATION_CANCEL_ACCEPTANCE",
  "body": {
    "operationId": "docId1",
    "delivered": false,
    "reason": null,
    "messageId": null
  }
}
```

**Критерии PASS:**
- ✅ `messageId` = null
- ✅ `delivered` = false

---

## 📎 Тестовые данные

**Файлы:**
- `operation-cancel/operation_cancel_valid.json`
- `operation-cancel/operation_cancel_invalid.json`
- `operation-cancel/operation_cancel_no_documentIds.json`
- `operation-cancel/operation_cancel_no_inn.json`
- `operation-cancel/operation_cancel_no_message_id.json`

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Kafka_Integration_Tests |
| **Папка** | `UC-7_Operation_Cancel/` |
| **Запросы** | `TC-OC-01` ... `TC-OC-05` |

---

**История изменений:**

| Дата | Версия | Изменение | Автор |
|------|--------|-----------|-------|
| 26.03.2026 | 1.0 | Первоначальная версия | Qwen Code |
