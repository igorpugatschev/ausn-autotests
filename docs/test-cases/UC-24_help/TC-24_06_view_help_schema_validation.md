# TC-UC-24_06: Просмотр раздела "Помощь" - проверка JSON Schema

**Use Case:** UC-24
**API Endpoint:** `GET /api/v1/help`
**Приоритет:** Medium
**Тип:** Boundary

---

## Описание

Проверка соответствия структуры ответа JSON Schema. Тест проверяет типы данных, обязательность полей и форматы значений в ответе API.

---

---

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Full_Test_Suite |
| **Файл** | `[postman/AUSN_Full_Test_Suite.postman_collection.json](postman/AUSN_Full_Test_Suite.postman_collection.json)` |
| **Папка** | `UC-24_Help/Boundary` |
| **Запрос** | `TC-24_06: GET /help — JSON Schema валидация` |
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
| 1 | Отправить запрос `GET /api/v1/help` | HTTP 200 OK |
| 2 | Валидировать ответ против JSON Schema | Все поля соответствуют схеме |
| 3 | Проверить типы данных | Соответствуют спецификации |
| 4 | Проверить обязательные поля | Все required поля присутствуют |

---

## Ожидаемый результат

**JSON Schema:**
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "required": [
    "faq",
    "bankContacts"
  ],
  "properties": {
    "faq": {
      "type": "array",
      "minItems": 1,
      "items": {
        "type": "object",
        "required": ["id", "question", "answer"],
        "properties": {
          "id": {
            "type": "integer",
            "minimum": 1
          },
          "question": {
            "type": "string",
            "minLength": 10,
            "maxLength": 500
          },
          "answer": {
            "type": "string",
            "minLength": 20,
            "maxLength": 5000
          }
        }
      }
    },
    "bankContacts": {
      "type": "object",
      "required": ["partnerName", "phone", "email"],
      "properties": {
        "partnerName": {
          "type": "string",
          "minLength": 1
        },
        "phone": {
          "type": "string",
          "pattern": "^\\+?[0-9\\s\\-\\(\\)]+$"
        },
        "email": {
          "type": "string",
          "format": "email"
        },
        "address": {
          "type": "string"
        },
        "supportHours": {
          "type": "string"
        }
      }
    }
  }
}
```

**Проверки:**
- Все required поля присутствуют
- Типы данных соответствуют схеме
- Форматы полей (email, phone) валидны
- `faq` содержит минимум 1 элемент
- Длины строк в допустимых пределах

---

## Постусловия

- Структура ответа соответствует спецификации
- Все поля прошли валидацию

---

## Примечания

- JSON Schema используется для автоматической валидации в CI/CD
- Нарушение схемы считается критической ошибкой API
