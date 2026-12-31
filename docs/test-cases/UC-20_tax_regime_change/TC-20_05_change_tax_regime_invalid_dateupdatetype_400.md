# TC-UC-20_05: Смена объекта налогообложения с невалидным dateUpdateType - ошибка валидации 400

**Use Case:** UC-20
**API Endpoint:** `POST /api/v1/application/change-tax-regime`
**Приоритет:** High
**Тип:** Negative (Validation)

---

## Описание

Проверка валидации поля dateUpdateType при смене объекта налогообложения. Система должна отклонить запрос с невалидным значением и вернуть ошибку 400.

---

---

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Full_Test_Suite |
| **Файл** | `[postman/AUSN_Full_Test_Suite.postman_collection.json](postman/AUSN_Full_Test_Suite.postman_collection.json)` |
| **Папка** | `UC-20_Tax_Regime_Change/Negative` |
| **Запрос** | `TC-20_04: Невалидный taxObject - ошибка валидации 400` |
| **Match** | `exact` ⚠️ **Warning:** duplicate_request |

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
| `dateUpdateType_invalid` | `INVALID_TYPE` | Невалидное значение |
| `dateUpdateType_wrong` | `TOMORROW` | Неправильное значение |
| `dateUpdateType_null` | `null` | Null значение |

---

## Шаги выполнения

| № | Действие | Ожидаемый результат |
|---|----------|---------------------|
| 1 | Отправить запрос с `dateUpdateType: "INVALID_TYPE"` | HTTP 400 Bad Request |
| 2 | Проверить тело ответа | Содержит ошибку валидации |
| 3 | Повторить с `dateUpdateType: "TOMORROW"` | HTTP 400 Bad Request |
| 4 | Повторить с `dateUpdateType: null` | HTTP 400 Bad Request |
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
  "taxObject": "INCOME_MINUS_EXPENSES",
  "dateUpdateType": "INVALID_TYPE"
}
```

**Ответ:**
```json
{
  "error": "VALIDATION_ERROR",
  "message": "Некорректное значение типа даты обновления",
  "details": [
    {
      "field": "dateUpdateType",
      "rejectedValue": "INVALID_TYPE",
      "message": "Допустимые значения: IMMEDIATELY, NEXT_YEAR"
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

**Допустимые значения dateUpdateType:**
- `IMMEDIATELY` — немедленно (только для ИП < 30 дней с регистрации)
- `NEXT_YEAR` — с 1 января следующего года (для всех остальных)

- Валидация должна проверять бизнес-правило:
  - `IMMEDIATELY` доступен только ИП с датой регистрации < 30 дней
  - Для ЮЛ и ИП > 30 дней только `NEXT_YEAR`
