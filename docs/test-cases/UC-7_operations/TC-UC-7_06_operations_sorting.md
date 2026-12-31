# TC-UC-7_06: Управление операциями - сортировка операций

**Use Case:** UC-7
**API Endpoint:** `GET /api/v1/operation`
**Приоритет:** Medium
**Тип:** Positive / Boundary

---

## Описание

Проверка сортировки операций по различным полям и в разных направлениях. Тестирование параметров sortBy и sortOrder.

---

---

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Full_Test_Suite |
| **Файл** | `[postman/AUSN_Full_Test_Suite.postman_collection.json](postman/AUSN_Full_Test_Suite.postman_collection.json)` |
| **Папка** | `UC-7_Operations/Negative` |
| **Запрос** | `TC-UC-7_06: Невалидное поле сортировки` |
| **Match** | `exact` |

> 💡 **Поиск в коллекции:** Используйте поиск по названию запроса в файле `postman/AUSN_Full_Test_Suite.postman_collection.json`

---

## Предусловия

- Налогоплательщик зарегистрирован на АУСН
- Пользователь авторизован в личном кабинете
- У налогоплательщика есть несколько операций

---

## Тестовые данные

| Параметр | Значение | Описание |
|----------|----------|----------|
| `inn` | `900000000031` | ИНН ИП |
| `token` | `test-token-00090000000000000000000000000000000000000000000000000` | Токен авторизации |
| `cashFlowDirection` | `INCOMING` | Тип операций |
| `page` | `0` | Номер страницы |
| `pageSize` | `100` | Размер страницы |

---

## Шаги выполнения

| № | Действие | Ожидаемый результат |
|---|----------|---------------------|
| 1 | Отправить запрос `GET /api/v1/operation?cashFlowDirection=INCOMING&sortBy=drawDate&sortOrder=DESC` | HTTP 200 OK |
| 2 | Извлечь даты операций из ответа | Массив дат |
| 3 | Проверить, что даты отсортированы по убыванию | Первая операция - самая свежая |
| 4 | Отправить запрос `GET /api/v1/operation?cashFlowDirection=INCOMING&sortBy=drawDate&sortOrder=ASC` | HTTP 200 OK |
| 5 | Проверить, что даты отсортированы по возрастанию | Первая операция - самая старая |
| 6 | Отправить запрос `GET /api/v1/operation?cashFlowDirection=INCOMING&sortBy=chargeDate&sortOrder=DESC` | HTTP 200 OK (если chargeDate поддерживается) |
| 7 | Отправить запрос `GET /api/v1/operation?cashFlowDirection=INCOMING&sortBy=amount&sortOrder=DESC` | HTTP 200 OK или HTTP 400 (если sortBy=amount не поддерживается) |
| 8 | Отправить запрос `GET /api/v1/operation?cashFlowDirection=INCOMING&sortBy=invalid_field&sortOrder=DESC` | HTTP 400 Bad Request |
| 9 | Отправить запрос `GET /api/v1/operation?cashFlowDirection=INCOMING&sortBy=drawDate&sortOrder=INVALID` | HTTP 400 Bad Request |

---

## Ожидаемый результат

- Сортировка по drawDate работает в обоих направлениях
- Сортировка по chargeDate работает (если поддерживается)
- Невалидные значения sortBy возвращают HTTP 400
- Невалидные значения sortOrder возвращают HTTP 400
- Операции корректно отсортированы в ответе

---

## Постусловия

- Изменений в системе не происходит

---

## Примечания

- API контракт определяет sortBy: drawDate / chargeDate
- sortOrder: ASC / DESC
- Важно для UX (пользователь может сортировать по дате)
