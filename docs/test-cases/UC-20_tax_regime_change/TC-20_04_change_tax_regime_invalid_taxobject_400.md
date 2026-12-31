# TC-UC-20_04: Смена объекта налогообложения с невалидным taxObject - ошибка валидации 400

**Use Case:** UC-20
**API Endpoint:** `POST /api/v1/application/change-tax-regime`
**Приоритет:** High
**Тип:** Negative (Validation)

---

## Описание

Проверка валидации поля taxObject при смене объекта налогообложения. Система должна отклонить запрос с невалидным значением и вернуть ошибку 400.

---

---

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Full_Test_Suite |
| **Файл** | `[postman/AUSN_Full_Test_Suite.postman_collection.json](postman/AUSN_Full_Test_Suite.postman_collection.json)` |
| **Папка** | `UC-20_Tax_Regime_Change/Negative` |
| **Запрос** | `TC-20_04: Невалидный taxObject - ошибка валидации 400` |
| **Match** | `exact` |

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
| `taxObject_invalid` | `INVALID_VALUE` | Невалидное значение |
| `taxObject_wrong` | `INCOME_EXPENSES` | Неправильное значение |
| `taxObject_null` | `null` | Null значение |

---

## Шаги выполнения

| № | Действие | Ожидаемый результат |
|---|----------|---------------------|
| 1 | Отправить запрос с `taxObject: "INVALID_VALUE"` | HTTP 400 Bad Request |
| 2 | Проверить тело ответа | Содержит ошибку валидации |
| 3 | Повторить с `taxObject: "INCOME_EXPENSES"` | HTTP 400 Bad Request |
| 4 | Повторить с `taxObject: null` | HTTP 400 Bad Request |
| 5 | Проверить, что заявка НЕ создана | UUID не присвоен |

---

## Ожидаемый результат

**Запрос:**
```json
{
  "inn": "900000000031",
  "ipInformation": {
    "lastName": "Первоисточник",
    "firstName": "Сократ",
    "middleName": "Сократович"
  },
  "updateRequestDate": "2026-03-23T10:00:00Z",
  "taxObject": "INVALID_VALUE",
  "dateUpdateType": "NEXT_YEAR"
}
```

**Ответ:**
```json
{
  "error": "VALIDATION_ERROR",
  "message": "Некорректное значение объекта налогообложения",
  "details": [
    {
      "field": "taxObject",
      "rejectedValue": "INVALID_VALUE",
      "message": "Допустимые значения: INCOME, INCOME_MINUS_EXPENSES"
    }
  ],
  "timestamp": "2026-03-23T10:00:00Z"
}
```

**Проверки:**
- HTTP статус код: 400 Bad Request
- Тело ответа содержит `error` = `VALIDATION_ERROR`
- Тело ответа содержит `details` с информацией о поле
- Заявка НЕ создана в БД

---

## Постусловия

- Заявка не создана
- Пользователь должен выбрать валидное значение

---

## Примечания

**Допустимые значения taxObject:**
- `INCOME` — доходы (ставка обычно 6%)
- `INCOME_MINUS_EXPENSES` — доходы минус расходы (ставка обычно 15%)

- Валидация должна быть на клиенте и сервере
- Важно проверять enum-значения строго
