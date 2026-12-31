# TC-UC-22_04: Изменение группы прав - некорректное значение permission

**Use Case:** UC-22
**API Endpoint:** `POST /api/v1/application/change_permission_request`
**Приоритет:** High
**Тип:** Negative

---

## Описание

Проверка обработки ошибки при передаче некорректного значения группы прав. Тест проверяет, что API возвращает ошибку 400 Bad Request при недопустимом значении поля `permission`.

---

---

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Full_Test_Suite |
| **Файл** | `[postman/AUSN_Full_Test_Suite.postman_collection.json](postman/AUSN_Full_Test_Suite.postman_collection.json)` |
| **Папка** | `UC-22_Permission_Change/Negative` |
| **Запрос** | `TC-22_04: POST /change-permission-request — некорректное permission (400)` |
| **Match** | `medium` |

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
| `invalidPermission` | `INVALID_VALUE` | Некорректное значение группы прав |

---

## Шаги выполнения

| № | Действие | Ожидаемый результат |
|---|----------|---------------------|
| 1 | Отправить запрос `POST /api/v1/application/change_permission_request` с некорректным `permission` | HTTP 400 Bad Request |
| 2 | Проверить тело ответа | Содержит ошибку валидации |
| 3 | Проверить структуру ошибки | Соответствует формату ошибок валидации |

---

## Ожидаемый результат

**Запрос:**
```json
{
  "inn": "900000000031",
  "permission": "INVALID_VALUE"
}
```

**Ответ:**
```json
{
  "error": "VALIDATION_ERROR",
  "message": "Недопустимое значение поля 'permission'. Допустимые значения: DEFAULT, AGGREGATES, TAXES",
  "timestamp": "2026-03-23T10:00:00Z",
  "field": "permission",
  "invalidValue": "INVALID_VALUE"
}
```

**Проверки:**
- HTTP статус код: 400 Bad Request
- Ответ содержит поле `error` = `VALIDATION_ERROR`
- Ответ содержит поле `message` (string, человекочитаемое описание)
- Ответ содержит поле `timestamp` (ISO 8601 datetime)
- Ответ содержит поле `field` = `permission`
- Ответ содержит поле `invalidValue` = `INVALID_VALUE`

---

## Постусловия

- Заявка не создана
- Группа прав не изменена
- Пользователь получил сообщение об ошибке валидации

---

## Примечания

- Допустимые значения `permission`:
  - `DEFAULT` - Минимальный доступ
  - `AGGREGATES` - Расширенный доступ
  - `TAXES` - Максимальный доступ
- Тест должен проверять все недопустимые значения:
  - Пустая строка
  - null
  - Неправильный регистр (default, aggregates, taxes)
  - Произвольные строки
