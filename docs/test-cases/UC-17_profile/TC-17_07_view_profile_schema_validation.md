# TC-UC-17_07: Просмотр профиля - проверка структуры ответа (JSON Schema)

**Use Case:** UC-17
**API Endpoint:** `GET /api/v1/taxpayer`
**Приоритет:** Medium
**Тип:** Validation

---

## Описание

Проверка соответствия структуры ответа API спецификации JSON Schema. Тест проверяет типы данных, обязательность полей и enum-значения.

---

---

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Full_Test_Suite |
| **Файл** | `[postman/AUSN_Full_Test_Suite.postman_collection.json](postman/AUSN_Full_Test_Suite.postman_collection.json)` |
| **Папка** | `UC-17_Profile/Positive` |
| **Запрос** | `TC-17_01: Просмотр профиля ИП - успешный сценарий` |
| **Match** | `high` ⚠️ **Warning:** duplicate_request |

> 💡 **Поиск в коллекции:** Используйте поиск по названию запроса в файле `postman/AUSN_Full_Test_Suite.postman_collection.json`

---

## Предусловия

- Пользователь авторизован в системе
- Налогоплательщик зарегистрирован на АУСН

---

## Тестовые данные

| Параметр | Значение | Описание |
|----------|----------|----------|
| `inn` | `900000000031` | ИНН ИП |
| `token` | `test-token-00090000000000000000000000000000000000000000000000000` | Токен авторизации |

---

## Шаги выполнения

| № | Действие | Ожидаемый результат |
|---|----------|---------------------|
| 1 | Отправить запрос `GET /api/v1/taxpayer` | HTTP 200 OK |
| 2 | Проверить наличие всех обязательных полей | Все поля присутствуют |
| 3 | Проверить типы данных полей | Соответствуют спецификации |
| 4 | Проверить enum-значения | Допустимые значения |
| 5 | Проверить формат дат | ISO 8601 |

---

## Ожидаемый результат

**JSON Schema для проверки:**

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "required": [
    "name",
    "taxObject",
    "inn",
    "registrationTime",
    "updateTime",
    "permissions"
  ],
  "properties": {
    "name": {
      "type": "string",
      "minLength": 1
    },
    "taxObject": {
      "type": "string",
      "enum": ["INCOME", "INCOME_MINUS_EXPENSES"]
    },
    "inn": {
      "type": "string",
      "pattern": "^[0-9]{10,12}$"
    },
    "kpp": {
      "type": ["string", "null"],
      "pattern": "^[0-9]{9}$"
    },
    "oktmo": {
      "type": ["string", "null"],
      "pattern": "^[0-9]{8,11}$"
    },
    "lastName": {
      "type": ["string", "null"]
    },
    "firstName": {
      "type": ["string", "null"]
    },
    "patronymic": {
      "type": ["string", "null"]
    },
    "phone": {
      "type": ["string", "null"]
    },
    "email": {
      "type": ["string", "null"],
      "format": "email"
    },
    "registrationTime": {
      "type": "string",
      "format": "date-time"
    },
    "unregistrationTime": {
      "type": ["string", "null"],
      "format": "date-time"
    },
    "unregistrationReason": {
      "type": ["string", "null"]
    },
    "updateTime": {
      "type": "string",
      "format": "date-time"
    },
    "contactPersonInfoUpdateTime": {
      "type": ["string", "null"],
      "format": "date-time"
    },
    "permissions": {
      "type": "array",
      "items": {
        "type": "string",
        "enum": ["DEFAULT", "AGGREGATES", "TAXES"]
      }
    },
    "successViolations": {
      "type": "array"
    }
  }
}
```

**Проверки:**
- Все `required` поля присутствуют
- Типы данных соответствуют schema
- `taxObject` имеет допустимое enum-значение
- `inn` соответствует паттерну (10-12 цифр)
- `kpp` (если есть) — 9 цифр
- Даты в формате ISO 8601
- `permissions` — массив с допустимыми значениями

---

## Постусловия

- Данные в БД не изменяются

---

## Примечания

- Тест можно автоматизировать с использованием библиотек JSON Schema validation
- Проверка структуры важна для интеграции с фронтендом
- При изменении API schema требует обновления
