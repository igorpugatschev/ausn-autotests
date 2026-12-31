# TC-UC-20_08: Проверка статуса заявки на смену объекта налогообложения - успешный сценарий

**Use Case:** UC-20
**API Endpoint:** `GET /api/v1/application/{applicationId}`
**Приоритет:** High
**Тип:** Positive

---

## Описание

Проверка получения статуса заявки на смену объекта налогообложения. Тест проверяет структуру ответа и корректность отображения статусов.

---

---

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Full_Test_Suite |
| **Файл** | `[postman/AUSN_Full_Test_Suite.postman_collection.json](postman/AUSN_Full_Test_Suite.postman_collection.json)` |
| **Папка** | `UC-20_Tax_Regime_Change/Positive` |
| **Запрос** | `POST Смена налогового режима` |
| **Match** | `medium` ⚠️ **Warning:** duplicate_request |

> 💡 **Поиск в коллекции:** Используйте поиск по названию запроса в файле `postman/AUSN_Full_Test_Suite.postman_collection.json`

---

## Предусловия

- Пользователь авторизован в системе
- Существует заявка на смену объекта налогообложения

---

## Тестовые данные

| Параметр | Значение | Описание |
|----------|----------|----------|
| `applicationId` | `660e8400-e29b-41d4-a716-446655440000` | ID заявки на смену объекта |
| `token` | `test-token-00090000000000000000000000000000000000000000000000000` | Токен авторизации |

---

## Шаги выполнения

| № | Действие | Ожидаемый результат |
|---|----------|---------------------|
| 1 | Отправить запрос `GET /api/v1/application/{applicationId}` с заголовком `Authorization: Bearer {token}` | HTTP 200 OK |
| 2 | Проверить поле `type` | Значение `CHANGE_TAX_REGIME` |
| 3 | Проверить поле `status` | `PROCESSING`, `SUCCESS`, `ERROR`, или `CANCELLED` |
| 4 | Проверить поле `createdAt` | Дата подачи заявки |
| 5 | Проверить поле `cancelable` | Boolean (true/false) |
| 6 | Проверить дополнительные поля | `expectedRegistrationDate`, `possibleRegistrationNextYearDate` |

---

## Ожидаемый результат

**Ответ:**
```json
{
  "id": "660e8400-e29b-41d4-a716-446655440000",
  "type": "CHANGE_TAX_REGIME",
  "status": "PROCESSING",
  "createdAt": "2026-03-23T10:00:00Z",
  "expectedRegistrationDate": null,
  "possibleRegistrationNextMonthDateList": [],
  "possibleRegistrationNextYearDate": null,
  "successViolations": [],
  "refusalToAccept": [],
  "cancelable": true,
  "cancellation": null,
  "integratorErrors": []
}
```

**Проверки:**
- HTTP статус код: 200 OK
- `type` = `CHANGE_TAX_REGIME`
- `status` имеет допустимое enum-значение
- `createdAt` в формате ISO 8601
- `cancelable` = boolean
- Структура соответствует спецификации

---

## Постусловия

- Данные в БД не изменяются
- Пользователь видит актуальный статус заявки

---

## Примечания

**Статусы уведомлений:**
- `INIT` / `IN_PROGRESS` — в обработке
- `PROCESSING` — в процессе
- `SUCCESS` — успешно
- `ERROR` — ошибка
- `CANCELLED` — отменено

**Поле `cancelable`:**
- `true` для статусов `INIT`, `IN_PROGRESS`, `PROCESSING`
- `false` для статусов `SUCCESS`, `ERROR`, `CANCELLED`

**Типы уведомлений:**
- `CHANGE_TAX_REGIME` — смена объекта налогообложения
- `CANCEL_TAX_REGIME` — отмена смены объекта налогообложения
