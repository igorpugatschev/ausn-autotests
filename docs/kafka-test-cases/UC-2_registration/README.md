# Тест-кейсы UC-2: Регистрация налогоплательщиков

**Use Case:** UC-2  
**Kafka-топики:** `ausn.taxpayers-in` → `ausn.taxpayers-out`  
**Unit-тест:** `TaxpayersOnDboConsumerTest.should process taxpayers on dbo message`  
**Всего тестов:** 4

---

## 📊 Сводная таблица

| ID | Название | Тип | Сценарий | Статус |
|----|----------|-----|----------|--------|
| TC-REG-01 | Валидный список ИНН | Positive | Успешная обработка | ✅ |
| TC-REG-02 | Невалидные ИНН | Negative | VALIDATION_FAILED | ✅ |
| TC-REG-03 | Отсутствует date | Negative | MISSING_REQUIRED_FIELD | ✅ |
| TC-REG-04 | Неверный тип | Negative | INVALID_MESSAGE_TYPE | ✅ |

---

## TC-REG-01: Валидный список ИНН

**Тип:** Positive  
**Сценарий:** Обработка валидного списка налогоплательщиков

### Предусловия

1. DBO отправил список налогоплательщиков на АУСН

### Шаги

1. Отправить `TAXPAYERS_ON_DBO` в `ausn.taxpayers-in`
2. ausn-core валидирует ИНН (список)
3. ausn-core проверяет обязательные поля (date)
4. ausn-core проверяет тип сообщения
5. Отправка `TAXPAYERS_ON_DBO_ACCEPTANCE` в `ausn.taxpayers-out`

### Ожидаемый результат

**Входящее сообщение:**
```json
{
  "type": "TAXPAYERS_ON_DBO",
  "body": {
    "date": "2025-04-28",
    "taxpayers": ["9000000002", "0987654321"]
  }
}
```

**Исходящее сообщение:**
```json
{
  "type": "TAXPAYERS_ON_DBO_ACCEPTANCE",
  "body": {
    "delivered": true,
    "reason": null
  }
}
```

**Критерии PASS:**
- ✅ `delivered` = true
- ✅ `reason` = null
- ✅ Все ИНН обработаны

---

## TC-REG-02: Невалидные ИНН

**Тип:** Negative  
**Сценарий:** Список содержит невалидные ИНН

### Ожидаемый результат

**Входящее сообщение:**
```json
{
  "type": "TAXPAYERS_ON_DBO",
  "body": {
    "date": "2025-04-28",
    "taxpayers": ["123", "", "invalid"]
  }
}
```

**Исходящее сообщение:**
```json
{
  "type": "TAXPAYERS_ON_DBO_ACCEPTANCE",
  "body": {
    "delivered": false,
    "reason": {
      "code": "VALIDATION_FAILED",
      "invalidItems": ["123", ""]
    }
  }
}
```

**Критерии PASS:**
- ✅ `delivered` = false
- ✅ `reason.code` = VALIDATION_FAILED
- ✅ `invalidItems` содержит невалидные ИНН

---

## TC-REG-03: Отсутствует date

**Тип:** Negative  
**Сценарий:** Обязательное поле date отсутствует

### Ожидаемый результат

**Входящее сообщение:**
```json
{
  "type": "TAXPAYERS_ON_DBO",
  "body": {
    "taxpayers": ["9000000002"]
    // date отсутствует
  }
}
```

**Исходящее сообщение:**
```json
{
  "type": "TAXPAYERS_ON_DBO_ACCEPTANCE",
  "body": {
    "delivered": false,
    "reason": {
      "code": "MISSING_REQUIRED_FIELD",
      "description": "Field 'date' is required"
    }
  }
}
```

**Критерии PASS:**
- ✅ `delivered` = false
- ✅ `reason.code` = MISSING_REQUIRED_FIELD

---

## TC-REG-04: Неверный тип сообщения

**Тип:** Negative  
**Сценарий:** Тип сообщения отличается от TAXPAYERS_ON_DBO

### Ожидаемый результат

**Входящее сообщение:**
```json
{
  "type": "WRONG_TYPE",
  "body": {
    "date": "2025-04-28",
    "taxpayers": ["9000000002"]
  }
}
```

**Исходящее сообщение:**
```json
{
  "type": "TAXPAYERS_ON_DBO_ACCEPTANCE",
  "body": {
    "delivered": false,
    "reason": {
      "code": "INVALID_MESSAGE_TYPE",
      "description": "Expected TAXPAYERS_ON_DBO"
    }
  }
}
```

**Критерии PASS:**
- ✅ `delivered` = false
- ✅ `reason.code` = INVALID_MESSAGE_TYPE

---

## 📎 Тестовые данные

**Файлы:**
- `taxpayers-on-dbo/taxpayers_on_dbo_valid.json`
- `taxpayers-on-dbo/taxpayers_on_dbo_invalid_inn.json`
- `taxpayers-on-dbo/taxpayers_on_dbo_missing_date.json`
- `taxpayers-on-dbo/taxpayers_on_dbo_wrong_type.json`

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Kafka_Integration_Tests |
| **Папка** | `UC-2_Registration/` |
| **Запросы** | `TC-REG-01` ... `TC-REG-04` |

---

**История изменений:**

| Дата | Версия | Изменение | Автор |
|------|--------|-----------|-------|
| 26.03.2026 | 1.0 | Первоначальная версия | Qwen Code |
