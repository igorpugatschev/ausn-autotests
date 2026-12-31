# TC-UC-3_03: Валидация обязательных полей для ЮЛ (отсутствие контактного лица)

**Use Case:** UC-3
**API Endpoint:** `POST /api/v1/application/registration`
**Приоритет:** High
**Тип:** Validation

---

## Описание

Проверка валидации обязательных полей контактного лица для юридического лица. Тест проверяет, что сервер возвращает ошибку при отсутствии обязательных полей `contactPersonLastName`, `contactPersonFirstName`, `contactPersonPatronymic`.

---

---

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Full_Test_Suite |
| **Файл** | `[postman/AUSN_Full_Test_Suite.postman_collection.json](postman/AUSN_Full_Test_Suite.postman_collection.json)` |
| **Папка** | `UC-3_Registration/Positive` |
| **Запрос** | `POST Регистрация` |
| **Match** | `high` ⚠️ **Warning:** duplicate_request |

> 💡 **Поиск в коллекции:** Используйте поиск по названию запроса в файле `postman/AUSN_Full_Test_Suite.postman_collection.json`

---

## Предусловия

- Пользователь авторизован в ДБО банка
- JWT-токен валиден
- Пользователь является ЮЛ

---

## Тестовые данные

| Параметр | Значение | Описание |
|----------|----------|----------|
| `inn` | `9000000027` | ИНН ЮЛ |
| `token` | `test-tokDukEFCDXC544BMqJCyuCdwPFr8W49WarVPCOrXTqvOqZ1tDDWvyT0eN` | Токен авторизации |
| `contactPersonLastName` | `null` | Фамилия отсутствует |

---

## Шаги выполнения

| № | Действие | Ожидаемый результат |
|---|----------|---------------------|
| 1 | Сформировать JSON запроса БЕЗ поля `contactPersonLastName` | JSON валиден, но отсутствует обязательное поле |
| 2 | Отправить POST запрос `/api/v1/application/registration` | HTTP 400 Bad Request |
| 3 | Проверить поле `status` в ответе | Значение: `"ERROR"` |
| 4 | Проверить поле `message` | Содержит: "Отсутствует обязательное поле: contactPersonLastName" |
| 5 | Проверить поле `errorCode` | Значение: `VALIDATION_ERROR` |
| 6 | Проверить поле `validationErrors` | Содержит массив с ошибкой для `contactPersonLastName` |
| 7 | Повторить тест БЕЗ `contactPersonFirstName` | HTTP 400 Bad Request |
| 8 | Повторить тест БЕЗ `contactPersonPatronymic` | HTTP 400 Bad Request |

---

## Ожидаемый результат

**Запрос (отсутствует фамилия контактного лица):**
```json
{
  "inn": "9000000027",
  "leInfo": {
    "kpp": "770000007",
    "organizationName": "ООО \"Отделенный страж\""
  },
  "contactPersonFirstName": "Иван",
  "contactPersonPatronymic": "Иванович",
  "taxObject": "INCOME",
  "expectedRegisterDate": 3,
  "registrationExpectedDate": "2027-01-01",
  "registrationRequestDate": "2026-03-23T10:15:30.123Z"
}
```

**Ответ:**
```json
{
  "timestamp": "2026-03-23T10:15:30.123Z",
  "status": 400,
  "error": "Bad Request",
  "message": "Отсутствуют обязательные поля",
  "errorCode": "VALIDATION_ERROR",
  "validationErrors": [
    {
      "field": "contactPersonLastName",
      "message": "Поле contactPersonLastName является обязательным для юридических лиц",
      "rejectedValue": null
    }
  ],
  "path": "/api/v1/application/registration"
}
```

---

## Постусловия

- Запрос отклонен из-за ошибок валидации
- Пользователь проинформирован об отсутствующих обязательных полях

---

## Примечания

- Для ЮЛ обязательные поля:
  - `contactPersonLastName` - фамилия контактного лица
  - `contactPersonFirstName` - имя контактного лица
  - `contactPersonPatronymic` - отчество контактного лица
- Для ИП эти поля НЕ требуются (используются поля из `ieInfo`)
- Поля `contactPersonPhone` и `contactPersonEmail` являются необязательными

