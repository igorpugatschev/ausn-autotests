# TC-UC-13_06: Ошибка 401 при отсутствии авторизации

**Use Case:** UC-13 (Просмотр списка сотрудников)  
**API Endpoint:** `GET /api/v1/employee`  
**Приоритет:** High  
**Тип:** Security  

---

## Описание

Проверка защиты endpoint от неавторизованных запросов.

---

---

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Full_Test_Suite |
| **Файл** | `[postman/AUSN_Full_Test_Suite.postman_collection.json](postman/AUSN_Full_Test_Suite.postman_collection.json)` |
| **Папка** | `UC-13_14_Employees/Positive` |
| **Запрос** | `GET Список сотрудников` |
| **Match** | `high` ⚠️ **Warning:** duplicate_request |

> 💡 **Поиск в коллекции:** Используйте поиск по названию запроса в файле `postman/AUSN_Full_Test_Suite.postman_collection.json`

---

## Предусловия

- Endpoint требует авторизацию

---

## Тестовые данные

| Параметр | Значение | Описание |
|----------|----------|----------|
| `token_invalid` | `invalid_token_12345` | Недействительный токен |

---

## Шаги выполнения

| № | Действие | Ожидаемый результат |
|---|----------|---------------------|
| 1 | Отправить запрос `GET /api/v1/employee?page=1&size=20` **без** заголовка Authorization | HTTP 401 Unauthorized |
| 2 | Отправить запрос `GET /api/v1/employee?page=1&size=20` с заголовком `Authorization: Bearer invalid_token_12345` | HTTP 401 Unauthorized |
| 3 | Проверить тело ответа | Содержит код ошибки и сообщение |
| 4 | Проверить код ошибки | `UNAUTHORIZED` или `AUTHENTICATION_REQUIRED` |

---

## Ожидаемый результат

- HTTP статус код: **401 Unauthorized**
- Доступ к API без валидного токена запрещён
- Тело ответа содержит информацию об ошибке авторизации

---

## Постусловия

- Изменения в системе отсутствуют

---

## Примечания

Тест проверяет безопасность API endpoint
