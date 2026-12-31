# TC-UC-4_04: Валидация типа отмены (некорректное значение type)

**Use Case:** UC-4
**API Endpoint:** `POST /api/v1/application/{id}/cancel_document`
**Приоритет:** Medium
**Тип:** Validation

---

## Описание

Проверка валидации поля `type` в запросе на отмену заявки. Тест проверяет, что сервер возвращает ошибку при передаче некорректного значения типа отмены.

---

---

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Full_Test_Suite |
| **Файл** | `[postman/AUSN_Full_Test_Suite.postman_collection.json](postman/AUSN_Full_Test_Suite.postman_collection.json)` |
| **Папка** | `UC-4_Cancel_Application/Positive` |
| **Запрос** | `POST Отмена документа` |
| **Match** | `medium` ⚠️ **Warning:** duplicate_request |

> 💡 **Поиск в коллекции:** Используйте поиск по названию запроса в файле `postman/AUSN_Full_Test_Suite.postman_collection.json`

---

## Предусловия

- Пользователь авторизован в ДБО банка
- JWT-токен валиден
- Пользователь имеет заявку на регистрацию

---

## Тестовые данные

| Параметр | Значение | Описание |
|----------|----------|----------|
| `inn` | `900000000031` | ИНН ИП |
| `token` | `test-token-00090000000000000000000000000000000000000000000000000` | Токен авторизации |
| `applicationId` | `a1b2c3d4-e5f6-7890-abcd-ef9000000002` | ID заявки |
| `type` | `INVALID_TYPE` | Некорректное значение типа |

---

## Шаги выполнения

| № | Действие | Ожидаемый результат |
|---|----------|---------------------|
| 1 | Сформировать JSON запроса с `type: "INVALID_TYPE"` | JSON валиден |
| 2 | Отправить POST запрос `/api/v1/application/{id}/cancel_document` | HTTP 400 Bad Request |
| 3 | Проверить поле `status` в ответе | Значение: `"ERROR"` |
| 4 | Проверить поле `message` | Содержит: "Некорректный тип уведомления" |
| 5 | Проверить поле `errorCode` | Значение: `INVALID_NOTIFICATION_TYPE` |
| 6 | Проверить поле `validationErrors` | Содержит информацию о допустимых значениях |
| 7 | Повторить с `type: ""` (пустая строка) | HTTP 400 Bad Request |
| 8 | Повторить с `type: null` | HTTP 400 Bad Request |
| 9 | Повторить с отсутствующим полем `type` | HTTP 400 Bad Request |

---

## Ожидаемый результат

**Запрос (некорректный тип):**
```json
{
  "type": "INVALID_TYPE",
  "cancelRequestDate": "2026-03-23T11:30:45.123Z"
}
```

**Ответ:**
```json
{
  "timestamp": "2026-03-23T11:30:45.123Z",
  "status": 400,
  "error": "Bad Request",
  "message": "Некорректный тип уведомления",
  "errorCode": "INVALID_NOTIFICATION_TYPE",
  "validationErrors": [
    {
      "field": "type",
      "message": "Допустимые значения: REGISTRATION, UNREGISTRATION, CHANGE_TAX_REGIME",
      "rejectedValue": "INVALID_TYPE"
    }
  ],
  "path": "/api/v1/application/a1b2c3d4-e5f6-7890-abcd-ef9000000002/cancel_document"
}
```

**Допустимые значения `type`:**
- `REGISTRATION` - отмена заявки на регистрацию
- `UNREGISTRATION` - отмена заявки на снятие с учета
- `CHANGE_TAX_REGIME` - отмена заявки на смену объекта налогообложения

---

## Постусловия

- Запрос отклонен из-за некорректного типа
- Пользователь проинформирован о допустимых значениях

---

## Примечания

- Поле `type` является обязательным
- Тип должен соответствовать типу исходной заявки
- Для отмены заявки на регистрацию используется `REGISTRATION`
