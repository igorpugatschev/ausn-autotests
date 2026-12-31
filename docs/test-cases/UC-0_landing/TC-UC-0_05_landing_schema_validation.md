# TC-UC-0_05: Проверка структуры ответа лендинг-страницы (валидация JSON Schema)

**Use Case:** UC-0
**API Endpoint:** `GET /api/v1/application`
**Приоритет:** Medium
**Тип:** Validation

---

## Описание

Проверка соответствия структуры ответа API спецификации JSON Schema. Тест проверяет, что все обязательные поля присутствуют и имеют корректные типы данных.

---

---

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Full_Test_Suite |
| **Файл** | `[postman/AUSN_Full_Test_Suite.postman_collection.json](postman/AUSN_Full_Test_Suite.postman_collection.json)` |
| **Папка** | `UC-0_Landing/Positive` |
| **Запрос** | `GET Список заявлений` |
| **Match** | `high` ⚠️ **Warning:** duplicate_request |

> 💡 **Поиск в коллекции:** Используйте поиск по названию запроса в файле `postman/AUSN_Full_Test_Suite.postman_collection.json`

---

## Предусловия

- Пользователь авторизован в ДБО банка
- Пользователь НЕ зарегистрирован в АУСН
- У пользователя есть валидный JWT-токен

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
| 1 | Отправить GET запрос `/api/v1/application` с заголовком `Authorization: Bearer {token}` | HTTP 200 OK |
| 2 | Проверить наличие корневого объекта `landingPage` | Поле присутствует, тип: object |
| 3 | Проверить поле `landingPage.description` | Тип: string, не пустое |
| 4 | Проверить поле `landingPage.taxRates` | Тип: object, содержит `income` и `incomeMinusExpenses` |
| 5 | Проверить поле `landingPage.conditions` | Тип: array, содержит элементы |
| 6 | Проверить поле `partnerInfo.bankName` | Тип: string, не пустое |
| 7 | Проверить поле `partnerInfo.features` | Тип: array |
| 8 | Проверить поле `knowledgeBaseUrl` | Тип: string, формат: URL |
| 9 | Проверить поле `registrationInstruction.steps` | Тип: array, минимум 4 элемента |
| 10 | Проверить поле `actions.checkPossibility` | Тип: string, формат: API path |
| 11 | Проверить поле `actions.register` | Тип: string, формат: API path |
| 12 | Проверить отсутствие лишних полей | Отсутствуют поля, не описанные в спецификации |

---

## Ожидаемый результат

**JSON Schema для валидации:**
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "required": [
    "landingPage",
    "partnerInfo",
    "knowledgeBaseUrl",
    "registrationInstruction",
    "actions"
  ],
  "properties": {
    "landingPage": {
      "type": "object",
      "required": ["description", "taxRates", "conditions", "benefits"],
      "properties": {
        "description": {"type": "string", "minLength": 10},
        "taxRates": {
          "type": "object",
          "required": ["income", "incomeMinusExpenses"],
          "properties": {
            "income": {"type": "number", "enum": [6]},
            "incomeMinusExpenses": {"type": "number", "enum": [15]}
          }
        },
        "conditions": {"type": "array", "items": {"type": "string"}},
        "benefits": {"type": "array", "items": {"type": "string"}}
      }
    },
    "partnerInfo": {
      "type": "object",
      "required": ["bankName", "description", "features"],
      "properties": {
        "bankName": {"type": "string", "minLength": 1},
        "description": {"type": "string"},
        "features": {"type": "array", "items": {"type": "string"}}
      }
    },
    "knowledgeBaseUrl": {"type": "string", "format": "uri"},
    "registrationInstruction": {
      "type": "object",
      "required": ["steps", "requiredDocuments", "deadlines"],
      "properties": {
        "steps": {"type": "array", "items": {"type": "string"}, "minItems": 4},
        "requiredDocuments": {"type": "array", "items": {"type": "string"}},
        "deadlines": {"type": "string"}
      }
    },
    "actions": {
      "type": "object",
      "required": ["checkPossibility", "register", "learnMore"],
      "properties": {
        "checkPossibility": {"type": "string", "pattern": "^/api/"},
        "register": {"type": "string", "pattern": "^/api/"},
        "learnMore": {"type": "string", "pattern": "^/api/"}
      }
    }
  }
}
```

---

## Постусловия

- Структура ответа соответствует спецификации
- Все обязательные поля присутствуют с корректными типами данных

---

## Примечания

- Тест может быть автоматизирован с использованием библиотек JSON Schema validation
- Формат URL для `knowledgeBaseUrl` должен быть валидным (http/https)
