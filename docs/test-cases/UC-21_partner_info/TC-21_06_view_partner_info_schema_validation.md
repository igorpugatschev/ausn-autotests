# TC-UC-21_06: Просмотр информации о партнёре - проверка JSON Schema

**Use Case:** UC-21
**API Endpoint:** `GET /api/v1/partner`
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
| **Match** | `low` ⚠️ **Low match** |

> 💡 **Поиск в коллекции:** Используйте поиск по названию запроса в файле `postman/AUSN_Full_Test_Suite.postman_collection.json`

---

## Предусловия

- Пользователь авторизован в системе
- Налогоплательщик зарегистрирован на АУСН
- Информационный партнёр подключён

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
| 1 | Отправить запрос `GET /api/v1/partner` | HTTP 200 OK |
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
    "partnerName",
    "inn",
    "permissionGroup",
    "availablePermissions"
  ],
  "properties": {
    "partnerName": {
      "type": "string",
      "minLength": 1,
      "description": "Название банка"
    },
    "inn": {
      "type": "string",
      "pattern": "^[0-9]{10}$|^[0-9]{12}$",
      "description": "ИНН банка (10 или 12 цифр)"
    },
    "kpp": {
      "type": "string",
      "pattern": "^[0-9]{9}$",
      "description": "КПП банка (9 символов)"
    },
    "address": {
      "type": "string",
      "minLength": 1,
      "description": "Адрес регистрации банка"
    },
    "phone": {
      "type": "string",
      "pattern": "^\\+?[0-9\\s\\-\\(\\)]+$",
      "description": "Телефон банка"
    },
    "email": {
      "type": "string",
      "format": "email",
      "description": "Email банка"
    },
    "permissionGroup": {
      "type": "string",
      "enum": ["DEFAULT", "AGGREGATES", "TAXES"],
      "description": "Группа прав"
    },
    "permissionDescription": {
      "type": "string",
      "description": "Описание группы прав"
    },
    "availablePermissions": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "minItems": 0,
      "description": "Список доступных прав"
    }
  }
}
```

**Проверки:**
- Все required поля присутствуют
- Типы данных соответствуют схеме
- Форматы полей (email, phone, inn) валидны
- `permissionGroup` имеет одно из допустимых значений
- `availablePermissions` - массив строк

---

## Постусловия

- Структура ответа соответствует спецификации
- Все поля прошли валидацию

---

## Примечания

- JSON Schema используется для автоматической валидации в CI/CD
- Нарушение схемы считается критической ошибкой API
