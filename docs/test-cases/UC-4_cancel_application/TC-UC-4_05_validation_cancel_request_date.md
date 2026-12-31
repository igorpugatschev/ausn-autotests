# TC-UC-4_05: Валидация даты отмены (отсутствие cancelRequestDate)

**Use Case:** UC-4
**API Endpoint:** `POST /api/v1/application/{id}/cancel_document`
**Приоритет:** Medium
**Тип:** Validation

---

## Описание

Проверка валидации обязательного поля `cancelRequestDate` в запросе на отмену заявки. Тест проверяет, что сервер возвращает ошибку при отсутствии даты отмены.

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
| `cancelRequestDate` | `null` / отсутствует | Дата отмены не передана |

---

## Шаги выполнения

| № | Действие | Ожидаемый результат |
|---|----------|---------------------|
| 1 | Сформировать JSON запроса БЕЗ поля `cancelRequestDate` | JSON валиден, но отсутствует обязательное поле |
| 2 | Отправить POST запрос `/api/v1/application/{id}/cancel_document` | HTTP 400 Bad Request |
| 3 | Проверить поле `status` в ответе | Значение: `"ERROR"` |
| 4 | Проверить поле `message` | Содержит: "Отсутствует обязательное поле: cancelRequestDate" |
| 5 | Проверить поле `errorCode` | Значение: `VALIDATION_ERROR` или `MISSING_REQUIRED_FIELD` |
| 6 | Проверить поле `validationErrors` | Содержит массив с ошибкой для `cancelRequestDate` |
| 7 | Повторить с некорректным форматом даты (`"2026-13-45"`) | HTTP 400 Bad Request |
| 8 | Повторить с датой в прошлом | HTTP 200 OK (допускается) |

---

## Ожидаемый результат

**Запрос (отсутствует дата):**
```json
{
  "type": "REGISTRATION"
}
```

**Ответ:**
```json
{
  "timestamp": "2026-03-23T11:30:45.123Z",
  "status": 400,
  "error": "Bad Request",
  "message": "Отсутствует обязательное поле: cancelRequestDate",
  "errorCode": "VALIDATION_ERROR",
  "validationErrors": [
    {
      "field": "cancelRequestDate",
      "message": "Поле cancelRequestDate является обязательным",
      "rejectedValue": null
    }
  ],
  "path": "/api/v1/application/a1b2c3d4-e5f6-7890-abcd-ef9000000002/cancel_document"
}
```

**Запрос с некорректным форматом даты:**
```json
{
  "type": "REGISTRATION",
  "cancelRequestDate": "2026-13-45T11:30:45.123Z"
}
```
→ HTTP 400, ошибка: "Некорректный формат даты"

---

## Постусловия

- Запрос отклонен из-за отсутствия обязательной даты
- Пользователь проинформирован об ошибке валидации

---

## Примечания

- Поле `cancelRequestDate` является обязательным согласно API контракту
- Формат даты: ISO 8601 (`YYYY-MM-DDTHH:MM:SS.sssZ`)
- Дата может быть в прошлом (техническая дата запроса)
- Обычно устанавливается сервером автоматически
