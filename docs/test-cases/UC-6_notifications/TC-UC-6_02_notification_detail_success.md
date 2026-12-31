# TC-UC-6_02: Просмотр уведомлений - детальная информация

**Use Case:** UC-6  
**API Endpoints:**
- `GET /api/v1/application`
- `GET /api/v1/application/{applicationId}`
**Приоритет:** High  
**Тип:** Positive

**Связанные задачи Jira:**
- PKAUSN-1266 — Расширить DTO в методах получения списка Application и Notification
- PKAUSN-1327 — Обновить DTO согласно реализации бэка

---

## Описание

Проверка загрузки детальной информации о конкретном уведомлении (заявлении). Сценарий просмотра деталей уведомления.

> ⚠️ **Изменения от 26.03.2026:** Структура ответа обновлена — поля вынесены во вложенные объекты `requestInfo` и `responseInfo`. Схема `ApplicationItemResponse` удалена.

---

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Full_Test_Suite |
| **Файл** | `postman/AUSN_Full_Test_Suite.postman_collection.json` |
| **Папка** | `UC-6_Notifications/Positive` |
| **Запрос** | `TC-UC-6_02: Детали уведомления - успешно` |
| **Match** | `exact` |

> 💡 **Поиск в коллекции:** Используйте поиск по названию запроса в файле `postman/AUSN_Full_Test_Suite.postman_collection.json`

---

## Предусловия

- Налогоплательщик зарегистрирован на АУСН
- Пользователь авторизован в личном кабинете
- У налогоплательщика есть хотя бы одно уведомление

---

## Тестовые данные

| Параметр | Значение | Описание |
|----------|----------|----------|
| `inn` | `900000000031` | ИНН ИП |
| `token` | `test-token-00090000000000000000000000000000000000000000000000000` | Токен авторизации |
| `applicationId` | `<UUID из списка уведомлений>` | ID уведомления |

---

## Шаги выполнения

| № | Действие | Ожидаемый результат |
|---|----------|---------------------|
| 1 | Получить список уведомлений: `GET /api/v1/application` | HTTP 200 OK |
| 2 | Извлечь `id` первого уведомления из `content[0].id` | UUID уведомления |
| 3 | Отправить запрос `GET /api/v1/application/{applicationId}` с извлеченным ID | HTTP 200 OK |
| 4 | Проверить структуру ответа | Присутствуют: `id`, `type`, `status`, `createAt`, `requestInfo`, `responseInfo` |
| 5 | Проверить поле `type` | Соответствует типу из списка уведомлений (REGISTRATION_APPLICATION, POSSIBILITY_TAXPAYER, UNREGISTRATION, CHANGE_TAX_REGIME, CANCEL_REGISTRATION, CANCEL_UNREGISTRATION, CANCEL_TAX_REGIME, CHANGE_PERMISSION, UNBOUND_PARTNER, CONTACT_PERSON_INFO_UPDATE) |
| 6 | Проверить поле `status` | ERROR, SUCCESS, PROCESSING или CANCELLED |
| 7 | Проверить поле `createAt` | Дата-время в формате `date-time` (ISO 8601) |
| 8 | Проверить объект `requestInfo` | Присутствуют поля: `reason`, `violationCodes`, `usnRegister`, `taxObject`, `eshnRegister` |
| 9 | Проверить объект `responseInfo` | Присутствуют поля: `cancelable`, `expectedRegistrationDate`, `possibleRegistrationNextMonthDateList`, `possibleRegistrationNextYearDate`, `successViolations`, `refusalToAccept`, `cancellation`, `integratorErrors` |
| 10 | Проверить поле `responseInfo.cancelable` | Boolean значение (можно ли отменить) |
| 11 | Проверить опциональные поля в `responseInfo` | `successViolations`, `refusalToAccept` (массивы CodeDescriptionResponse), `integratorErrors` (массив строк) — если применимо |
| 12 | Проверить опциональные поля в `requestInfo` | `violationCodes` (массив строк), `usnRegister`, `eshnRegister` (boolean), `taxObject` (string) — если применимо |

---

## Ожидаемый результат

- HTTP 200 OK на оба запроса
- Детальная информация загружена успешно
- Данные согласованы между списком и детальным просмотром
- Тип уведомления определяет набор дополнительных полей в `requestInfo` и `responseInfo`
- Поле `responseInfo.cancelable` корректно отражает возможность отмены

---

## Пример ответа API

```json
{
  "id": "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11",
  "type": "REGISTRATION_APPLICATION",
  "createAt": "2026-03-26T10:00:00Z",
  "status": "PROCESSING",
  "requestInfo": {
    "reason": "string",
    "violationCodes": ["string"],
    "usnRegister": true,
    "taxObject": "string",
    "eshnRegister": true
  },
  "responseInfo": {
    "expectedRegistrationDate": "2026-04-01",
    "possibleRegistrationNextMonthDateList": ["2026-04-01", "2026-04-15"],
    "possibleRegistrationNextYearDate": "2027-01-01",
    "successViolations": [
      {
        "code": "string",
        "description": "string"
      }
    ],
    "refusalToAccept": [
      {
        "code": "string",
        "description": "string"
      }
    ],
    "cancelable": true,
    "cancellation": {
      "cancellationDate": "2026-03-26T12:00:00Z",
      "reason": "string"
    },
    "integratorErrors": ["string"]
  }
}
```

---

## Постусловия

- Изменений в системе не происходит (read-only запрос)

---

## Примечания

- Разные типы уведомлений могут иметь разную структуру деталей
- UC-6 описывает специфику для:
  - Уведомление на регистрацию на АУСН
  - Уведомление на проверку возможности постановки на АУСН
- **Изменения в DTO (март 2026):**
  - Удалена схема `ApplicationItemResponse`
  - Поля верхнего уровня перемещены во вложенные объекты `requestInfo` и `responseInfo`
  - Добавлены новые схемы: `RequestInfoResponse`, `ResponseInfoResponse`

---

## Связанные документы

| Документ | Описание |
|----------|----------|
| [docs/use-cases-wiki/UC-6_notifications.md](../../use-cases-wiki/UC-6_notifications.md) | Описание Use Case 6 |
| [postman/api-docs.json](../../../postman/api-docs.json) | Swagger/OpenAPI спецификация |
| [docs/test-cases/UC-6_notifications/README.md](README.md) | Обзор тест-кейсов UC-6 |
