# TC-UC-1_05: Просмотр дашборда - проверка структуры JSON-ответа

**Use Case:** UC-1
**API Endpoints:** 
- `GET /api/v1/operation/recent`
- `GET /api/v1/accrual/ens`
- `GET /api/v1/accrual/oss`
- `GET /api/v1/accrual/income-sums`
**Приоритет:** High
**Тип:** Positive / Validation

---

## Описание

Детальная проверка структуры JSON-ответов всех эндпоинтов дашборда. Соответствие полей API контракту, типы данных, обязательные поля.

---

---

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Full_Test_Suite |
| **Файл** | `[postman/AUSN_Full_Test_Suite.postman_collection.json](postman/AUSN_Full_Test_Suite.postman_collection.json)` |
| **Папка** | `UC-1_Dashboard/Positive` |
| **Запрос** | `TC-UC-1_05: Проверка структуры JSON - ENS` |
| **Match** | `exact` ⚠️ **Warning:** duplicate_request |

> 💡 **Поиск в коллекции:** Используйте поиск по названию запроса в файле `postman/AUSN_Full_Test_Suite.postman_collection.json`

---

## Предусловия

- Налогоплательщик зарегистрирован на АУСН
- Пользователь авторизован в личном кабинете
- В системе есть хотя бы одна операция

---

## Тестовые данные

| Параметр | Значение | Описание |
|----------|----------|----------|
| `inn` | `900000000031` | ИНН ИП |
| `token` | `test-token-00090000000000000000000000000000000000000000000000000` | Токен авторизации |
| `page` | `0` | Номер страницы |
| `pageSize` | `10` | Размер страницы |

---

## Шаги выполнения

| № | Действие | Ожидаемый результат |
|---|----------|---------------------|
| 1 | Отправить запрос `GET /api/v1/operation/recent?page=0&pageSize=10` | HTTP 200 OK |
| 2 | Проверить наличие обязательных полей в корне ответа | `content` (Array), `pageSize` (Short), `page` (Short) |
| 3 | Проверить структуру элементов массива `content[]` | Каждое поле: `date` (Date), `counterparty` (String), `amount` (Decimal), `paymentPurpose` (String), `docNo` (String) |
| 4 | Проверить типы данных | `amount` - числовой (Decimal), `date` - дата или строка в формате даты |
| 5 | Отправить запрос `GET /api/v1/accrual/ens` | HTTP 200 OK |
| 6 | Проверить поля ответа ENS | `balance` (Decimal), `date` (DateTime) - оба обязательны |
| 7 | Отправить запрос `GET /api/v1/accrual/oss` | HTTP 200 OK |
| 8 | Проверить поля ответа OSS | `balance` (Decimal), `date` (DateTime) - оба обязательны |
| 9 | Отправить запрос `GET /api/v1/accrual/income-sums` | HTTP 200 OK |
| 10 | Проверить поля ответа Income Sums | `month` (Short), `year` (Integer), `totalIncomeBankSum`, `totalExpensesBankSum`, `totalIncomeKKTSum`, `totalExpensesKKTSum` (все Decimal) |

---

## Ожидаемый результат

- Все ответы соответствуют API контракту
- Обязательные поля присутствуют всегда
- Типы данных корректны (числа - числа, даты - даты/строки)
- Нет лишних полей, не описанных в контракте
- Массив `content` всегда возвращается (даже пустой)

---

## Постусловия

- Изменений в системе не происходит

---

## Примечания

- Важно для интеграции с фронтендом
- Нарушение структуры может сломать UI
- Decimal значения могут приходить как строки (зависит от сериализатора)
