# TC-UC-16_12: Валидация периода начисления (месяц и год)

**Use Case:** UC-16 (Заполнение и отправка расчёта НДФЛ)
**API Endpoint:** `POST /api/v1/pit-report/{id}/employee`
**Приоритет:** Medium
**Тип:** Boundary (Validation)

---

## Описание

Проверка валидации граничных значений для периода начисления (месяц 1-12, год >= 2022).

---

---

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Full_Test_Suite |
| **Файл** | `[postman/AUSN_Full_Test_Suite.postman_collection.json](postman/AUSN_Full_Test_Suite.postman_collection.json)` |
| **Папка** | `UC-2_Possibility_Check/Positive` |
| **Запрос** | `POST Проверка возможности — ИП` |
| **Match** | `low` ⚠️ **Low match** |

> 💡 **Поиск в коллекции:** Используйте поиск по названию запроса в файле `postman/AUSN_Full_Test_Suite.postman_collection.json`

---

## Предусловия

- Пользователь авторизован в системе АУСН
- Налогоплательщик зарегистрирован на АУСН
- Существует отчёт НДФЛ в статусе `CREATED`

---

## Тестовые данные

| Параметр | Значение | Описание |
|----------|----------|----------|
| `inn` | `900000000031` | ИНН налогоплательщика (ИП) |
| `token` | `test-tok...` | Токен авторизации |
| `reportId` | `{UUID}` | ID отчёта НДФЛ |
| `employeeId` | `{UUID}` | ID сотрудника |

---

## Шаги выполнения

| № | Действие | Ожидаемый результат |
|---|----------|---------------------|
| 1 | Отправить запрос с `paymentCalculationMonth: 0` | HTTP 400 Bad Request |
| 2 | Проверить сообщение об ошибке | Содержит: "Месяц должен быть от 1 до 12" |
| 3 | Отправить запрос с `paymentCalculationMonth: 13` | HTTP 400 Bad Request |
| 4 | Проверить сообщение об ошибке | Содержит: "Месяц должен быть от 1 до 12" |
| 5 | Отправить запрос с `paymentCalculationYear: 2021` | HTTP 400 Bad Request |
| 6 | Проверить сообщение об ошибке | Содержит: "Год должен быть >= 2022" |
| 7 | Отправить запрос с `paymentCalculationMonth: 1` и `paymentCalculationYear: 2022` | HTTP 201 Created |
| 8 | Проверить успешное создание | Сотрудник добавлен |
| 9 | Отправить запрос с `paymentCalculationMonth: 12` и `paymentCalculationYear: 2026` | HTTP 201 Created |
| 10 | Проверить успешное создание | Сотрудник добавлен |

---

## Примеры тел запросов

**Невалидный (месяц 0):**
```json
{
  "employeeId": "550e8400-e29b-41d4-a716-446655440001",
  "employeeIncomeInfo": [
    {
      "paymentCalculationMonth": 0,
      "paymentCalculationYear": 2026,
      "paymentCode": "2000",
      "paymentAmount": 50000
    }
  ]
}
```

**Невалидный (год 2021):**
```json
{
  "employeeId": "550e8400-e29b-41d4-a716-446655440001",
  "employeeIncomeInfo": [
    {
      "paymentCalculationMonth": 3,
      "paymentCalculationYear": 2021,
      "paymentCode": "2000",
      "paymentAmount": 50000
    }
  ]
}
```

**Валидный (граничные значения):**
```json
{
  "employeeId": "550e8400-e29b-41d4-a716-446655440001",
  "employeeIncomeInfo": [
    {
      "paymentCalculationMonth": 1,
      "paymentCalculationYear": 2022,
      "paymentCode": "2000",
      "paymentAmount": 50000
    }
  ]
}
```

---

## Ожидаемый результат

- HTTP 400 Bad Request для невалидных значений месяца (0, 13)
- HTTP 400 Bad Request для невалидного года (2021)
- HTTP 201 Created для валидных граничных значений (месяц 1-12, год >= 2022)

---

## Постусловия

- Для невалидных запросов: изменения отсутствуют
- Для валидных запросов: сотрудник добавлен в отчёт

---

## Примечания

Тест проверяет граничные значения для периода начисления согласно требованиям API.
