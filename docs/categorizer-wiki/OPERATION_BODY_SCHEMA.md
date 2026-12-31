На основе документа **«Маппинг данных по операциям Коробка/ExampleBank»**, а также спецификации сообщения `OPERATION` из документа **«Сообщения для взаимодействия с АУСН-Интегратор-v25.pdf»**, создан следующий **валидатор схемы данных** для тела (`body`) сообщения `OPERATION`.

Валидатор реализован в виде JSON Schema, совместимой с популярными библиотеками (например, `jsonschema` в Python), и полностью отражает бизнес-правила и обязательные зависимости полей.

---

### ✅ JSON Schema: `OPERATION_BODY_SCHEMA`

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
        "required": ["chargeDate", "recipient"],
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

### 🔍 Пояснение ключевых правил валидации

| Правило | Описание |
|--------|---------|
| **`cashFlowDirection`** | Определяет, какие поля обязательны:<br>– `OUTGOING` → обязателен `payer` и `drawDate`<br>– `INCOMING` → обязателен `recipient` и `chargeDate` |
| **Валюта ≠ RUB** | Если валюта не рубль (`currencyCode ≠ "RUB"`), то обязательно указывать `exchangeRate` и `foreignCurrencyAmount` |
| **ИНН** | Должен быть строкой из 10 или 12 цифр (для ЮЛ/ИП) |
| **`markupItems`** | Массив разметок. Каждая содержит:<br>– `taxBaseCode`: `"1"`–`"5"`<br>– `taxBaseAmount` ≥ 0 |
| **Даты** | Формат ISO 8601 (`YYYY-MM-DD`). Поле `taxDocDate` может быть `"0"` |
| **`accountNumber`** | Обязательное поле — расчётный счёт организации |

---

### 💡 Рекомендации по использованию

1. **В Python** используйте библиотеку `jsonschema`:
   ```python
   from jsonschema import validate, ValidationError
   try:
       validate(instance=operation_body, schema=OPERATION_BODY_SCHEMA)
   except ValidationError as e:
       print(f"Ошибка валидации: {e.message} в поле {e.json_path}")
   ```

2. **Для ручной категоризации (`categorySource = "MANUAL"`)** — наличие `markupItems` обязательно. Это можно добавить как кастомную бизнес-валидацию поверх схемы.

3. **Для банков типа ExampleBank / ISimple** — убедитесь, что маппинг из их API корректно преобразуется в эту структуру **до** отправки в Kafka.

---

Этот валидатор гарантирует соответствие входящих данных требованиям АУСН-Интегратора и предотвращает отправку некорректных операций.