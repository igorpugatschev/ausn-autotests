# TC-UC-3_02: Успешная регистрация на АУСН (ЮЛ)

**Use Case:** UC-3
**API Endpoint:** `POST /api/v1/application/registration`
**Приоритет:** High
**Тип:** Positive

---

## Описание

Проверка успешной подачи заявки на регистрацию юридического лица на АУСН. Тест проверяет, что ЮЛ может подать уведомление о переходе на АУСН и получить ID заявки.

---

---

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Full_Test_Suite |
| **Файл** | `[postman/AUSN_Full_Test_Suite.postman_collection.json](postman/AUSN_Full_Test_Suite.postman_collection.json)` |
| **Папка** | `UC-3_Registration/Positive` |
| **Запрос** | `POST Регистрация` |
| **Match** | `exact` ⚠️ **Warning:** duplicate_request |

> 💡 **Поиск в коллекции:** Используйте поиск по названию запроса в файле `postman/AUSN_Full_Test_Suite.postman_collection.json`

---

## Предусловия

- Пользователь авторизован в ДБО банка
- Пользователь НЕ зарегистрирован в АУСН
- Пользователь успешно прошел проверку возможности (UC-2)
- Отсутствуют нарушения для применения АУСН

---

## Тестовые данные

| Параметр | Значение | Описание |
|----------|----------|----------|
| `inn` | `9000000027` | ИНН ЮЛ |
| `kpp` | `770000007` | КПП организации |
| `token` | `test-tokDukEFCDXC544BMqJCyuCdwPFr8W49WarVPCOrXTqvOqZ1tDDWvyT0eN` | Токен авторизации |
| `organizationName` | `ООО «Тестовая организация 09»` | Название организации |
| `contactPersonLastName` | `Иванов` | Фамилия контактного лица |
| `contactPersonFirstName` | `Иван` | Имя контактного лица |
| `contactPersonPatronymic` | `Иванович` | Отчество контактного лица |
| `taxObject` | `INCOME` | Объект налогообложения: Доходы |
| `expectedRegisterDate` | `3` | Режим выбора конкретной даты постановки |
| `registrationExpectedDate` | `2027-01-01` | Ожидаемая дата перехода (1 января следующего года) |

---

## Шаги выполнения

| № | Действие | Ожидаемый результат |
|---|----------|---------------------|
| 1 | Сформировать JSON запроса с данными ЮЛ | JSON валиден |
| 2 | Отправить POST запрос `/api/v1/application/registration` с заголовком `Authorization: Bearer {token}` | HTTP 200 OK или HTTP 201 Created |
| 3 | Проверить поле `uuid` в ответе | Содержит валидный UUID заявки |
| 4 | Проверить поле `status` | Значение: `"PROCESSING"` или `"PENDING"` |
| 5 | Проверить поле `message` | Содержит: "Уведомление успешно отправлено" |
| 6 | Проверить поле `createdAt` | Содержит дату и время подачи заявки |
| 7 | Проверить поле `expectedRegistrationDate` | Соответствует запрошенной дате (1 января следующего года) |
| 8 | Проверить поле `cancelable` | Значение: `true` (можно отменить) |

---

## Ожидаемый результат

**Запрос:**
```json
{
  "inn": "9000000027",
  "leInfo": {
    "kpp": "770000007",
    "organizationName": "ООО \"Отделенный страж\""
  },
  "contactPersonLastName": "Иванов",
  "contactPersonFirstName": "Иван",
  "contactPersonPatronymic": "Иванович",
  "contactPersonPhone": "+7 (999) 123-45-67",
  "contactPersonEmail": "ooo@example.com",
  "taxObject": "INCOME",
  "expectedRegisterDate": 3,
  "registrationExpectedDate": "2027-01-01",
  "registrationRequestDate": "2026-03-23T10:15:30.123Z",
  "permissionGroupsList": ["TAXES"]
}
```

**Ответ:**
```json
{
  "uuid": "b2c3d4e5-f6a7-8901-bcde-f90000000021",
  "status": "PROCESSING",
  "message": "Уведомление успешно отправлено",
  "createdAt": "2026-03-23T10:15:30.123Z",
  "expectedRegistrationDate": "2027-01-01",
  "cancelable": true,
  "trackingUrl": "/api/v1/application/b2c3d4e5-f6a7-8901-bcde-f90000000021"
}
```

---

## Постусловия

- Заявка на регистрацию отправлена в ФНС
- Создана запись в БД со статусом `PROCESSING`
- Пользователь может отслеживать статус в разделе "Уведомления"
- Пользователь может отменить заявку (UC-4)

---

## Примечания

- Для ЮЛ доступна регистрация только с 1-го числа следующего года (согласно НК РФ)
- `expectedRegisterDate` — числовой режим выбора даты; конкретная дата передаётся в `registrationExpectedDate`.
- Для ЮЛ обязательны поля контактного лица: `contactPersonLastName`, `contactPersonFirstName`, `contactPersonPatronymic`
- `permissionGroupsList`: ["TAXES"] - максимальный доступ (рекомендуется)
- Время ответа API: < 1000ms

