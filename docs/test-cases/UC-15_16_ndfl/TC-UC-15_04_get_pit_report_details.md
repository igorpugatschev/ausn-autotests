# TC-UC-15_03: Получение детальной информации об отчёте НДФЛ

**Use Case:** UC-15 (Просмотр расчетов НДФЛ)
**API Endpoint:** `GET /api/v1/pit-report/{id}`
**Приоритет:** High
**Тип:** Positive

---

## Описание

Проверка успешного получения детальной информации об отчёте НДФЛ, включая сведения о реорганизации и список сотрудников.

---

---

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Full_Test_Suite |
| **Файл** | `[postman/AUSN_Full_Test_Suite.postman_collection.json](postman/AUSN_Full_Test_Suite.postman_collection.json)` |
| **Папка** | `UC-15_16_NDFL/Positive` |
| **Запрос** | `GET Список НДФЛ` |
| **Match** | `medium` ⚠️ **Warning:** duplicate_request |

> 💡 **Поиск в коллекции:** Используйте поиск по названию запроса в файле `postman/AUSN_Full_Test_Suite.postman_collection.json`

---

## Предусловия

- Пользователь авторизован в системе АУСН
- Налогоплательщик зарегистрирован на АУСН
- В системе существует отчёт НДФЛ с известным `reportId`

---

## Тестовые данные

| Параметр | Значение | Описание |
|----------|----------|----------|
| `inn` | `900000000031` | ИНН налогоплательщика (ИП) |
| `token` | `test-tok...` | Токен авторизации |
| `reportId` | `{UUID}` | ID существующего отчёта НДФЛ |

---

## Шаги выполнения

| № | Действие | Ожидаемый результат |
|---|----------|---------------------|
| 1 | Получить список отчётов: `GET /api/v1/pit-report` | HTTP 200 OK |
| 2 | Извлечь `reportId` первого отчёта из массива `content` | Например, `550e8400-e29b-41d4-a716-446655440000` |
| 3 | Отправить запрос `GET /api/v1/pit-report/{reportId}` с заголовком `Authorization: Bearer {token}` | HTTP 200 OK |
| 4 | Проверить структуру ответа | Присутствует объект `report` |
| 5 | Проверить поля объекта `report` | Присутствуют: `id`, `reportName`, `status`, `deletable`, `incomeSum`, `deductionSum`, `taxBaseSum`, `calculatedTaxAmount`, `withholdTaxAmount`, `actualPaymentDate`, `employees` |
| 6 | Проверить массив `employees` | Содержит объекты сотрудников с полями: `id`, `inn`, `snils`, `lastName`, `firstName`, `patronymic`, `employeeIncomeInfo` |
| 7 | Проверить поле `status` | Соответствует одному из: CREATED, CALCULATING, CALCULATED, SENT, SUCCESS, FAILED |
| 8 | Проверить поле `reorganizationInfo` (если есть) | Содержит: `code`, `inn`, `kpp` |

---

## Ожидаемый результат

- HTTP статус код: **200 OK**
- Тело ответа содержит полную информацию об отчёте НДФЛ
- Массив `employees` содержит данные о сотрудниках в отчёте
- Числовые поля (`incomeSum`, `deductionSum`, `taxBaseSum`, `calculatedTaxAmount`) имеют корректные значения

---

## Постусловия

- Изменения в системе отсутствуют

---

## Примечания

Тест проверяет получение детальной информации об отчёте. Поле `reorganizationInfo` может отсутствовать, если отчёт не связан с реорганизацией.
