# TC-UC-3_04: Валидация объекта налогообложения (некорректное значение)

**Use Case:** UC-3
**API Endpoint:** `POST /api/v1/application/registration`
**Приоритет:** High
**Тип:** Validation

---

## Описание

Проверка валидации поля `taxObject` (объект налогообложения). Тест проверяет, что сервер возвращает ошибку при передаче некорректного значения, отличного от `INCOME` или `INCOME_MINUS_EXPENSES`.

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
- Пользователь НЕ зарегистрирован в АУСН

---

## Тестовые данные

| Параметр | Значение | Описание |
|----------|----------|----------|
| `inn` | `900000000031` | ИНН ИП |
| `token` | `test-token-00090000000000000000000000000000000000000000000000000` | Токен авторизации |
| `taxObject` | `INVALID_VALUE` | Некорректное значение объекта налогообложения |

---

## Шаги выполнения

| № | Действие | Ожидаемый результат |
|---|----------|---------------------|
| 1 | Сформировать JSON запроса с некорректным `taxObject: "INVALID_VALUE"` | JSON валиден |
| 2 | Отправить POST запрос `/api/v1/application/registration` | HTTP 400 Bad Request |
| 3 | Проверить поле `status` в ответе | Значение: `"ERROR"` |
| 4 | Проверить поле `message` | Содержит: "Некорректное значение объекта налогообложения" |
| 5 | Проверить поле `errorCode` | Значение: `INVALID_TAX_OBJECT` |
| 6 | Проверить поле `validationErrors` | Содержит информацию о допустимых значениях |
| 7 | Повторить с `taxObject: "USN"` (устаревшее название) | HTTP 400 Bad Request |
| 8 | Повторить с `taxObject: ""` (пустая строка) | HTTP 400 Bad Request |
| 9 | Повторить с `taxObject: null` | HTTP 400 Bad Request |

---

## Ожидаемый результат

**Запрос (некорректное значение):**
```json
{
  "inn": "900000000031",
  "ieInfo": {
    "lastName": "ОТВАЖИВАЮЩИЙ",
    "firstName": "ПЕРВОИСТОЧНИК",
    "middleName": "СОКРАТОВИЧ"
  },
  "taxObject": "INVALID_VALUE",
  "expectedRegisterDate": "2026-04-01",
  "registrationRequestDate": "2026-03-23T10:15:30.123Z"
}
```

**Ответ:**
```json
{
  "timestamp": "2026-03-23T10:15:30.123Z",
  "status": 400,
  "error": "Bad Request",
  "message": "Некорректное значение объекта налогообложения",
  "errorCode": "INVALID_TAX_OBJECT",
  "validationErrors": [
    {
      "field": "taxObject",
      "message": "Допустимые значения: INCOME, INCOME_MINUS_EXPENSES",
      "rejectedValue": "INVALID_VALUE"
    }
  ],
  "path": "/api/v1/application/registration"
}
```

**Допустимые значения:**
- `INCOME` - Доходы (налоговая ставка 6%)
- `INCOME_MINUS_EXPENSES` - Доходы, уменьшенные на величину расходов (налоговая ставка 15%)

---

## Постусловия

- Запрос отклонен из-за некорректного значения
- Пользователь проинформирован о допустимых значениях

---

## Примечания

- Объект налогообложения выбирается из выпадающего списка
- Два возможных значения согласно API контракту:
  - `INCOME` (Доходы)
  - `INCOME_MINUS_EXPENSES` (Доходы минус Расходы)
- Валидация выполняется по enum-значениям
