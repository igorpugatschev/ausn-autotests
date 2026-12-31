# TC-UC-16_03: Добавление второго дохода сотруднику в отчёт НДФЛ

**Use Case:** UC-16 (Заполнение и отправка расчёта НДФЛ)
**API Endpoint:** `PUT /api/v1/pit-report/{reportId}/employee/{employeeId}`
**Приоритет:** Medium
**Тип:** Positive

---

## Описание

Проверка успешного добавления дополнительного дохода сотруднику в существующий отчёт НДФЛ (редактирование отчёта по сотруднику).

---

---

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Full_Test_Suite |
| **Файл** | `[postman/AUSN_Full_Test_Suite.postman_collection.json](postman/AUSN_Full_Test_Suite.postman_collection.json)` |
| **Папка** | `UC-5_Messages/Positive` |
| **Запрос** | `TC-UC-5_07: Отметка сообщения как прочитанное` |
| **Match** | `low` ⚠️ **Low match** |

> 💡 **Поиск в коллекции:** Используйте поиск по названию запроса в файле `postman/AUSN_Full_Test_Suite.postman_collection.json`

---

## Предусловия

- Пользователь авторизован в системе АУСН
- Налогоплательщик зарегистрирован на АУСН
- Существует отчёт НДФЛ в статусе `CREATED` или `CALCULATED`
- В отчёте есть сотрудник с известным `employeeId`

---

## Тестовые данные

| Параметр | Значение | Описание |
|----------|----------|----------|
| `inn` | `900000000031` | ИНН налогоплательщика (ИП) |
| `token` | `test-tok...` | Токен авторизации |
| `reportId` | `{UUID}` | ID отчёта НДФЛ |
| `employeeId` | `{UUID}` | ID сотрудника в отчёте |
| `paymentCalculationMonth` | `2` | Месяц дополнительного дохода (февраль) |
| `paymentCalculationYear` | `2026` | Год дополнительного дохода |
| `paymentCode` | `2012` | Код выплаты (отпускные) |
| `paymentAmount` | `25000` | Сумма дополнительного дохода |

---

## Шаги выполнения

| № | Действие | Ожидаемый результат |
|---|----------|---------------------|
| 1 | Получить текущий отчёт по сотруднику: `GET /api/v1/pit-report/{reportId}/employee/{employeeId}` | HTTP 200 OK |
| 2 | Извлечь текущие данные о доходах сотрудника | Массив `employeeIncomeInfo` |
| 3 | Добавить новый доход в массив `employeeIncomeInfo` | Новый объект с `paymentCalculationMonth: 2` |
| 4 | Отправить запрос `PUT /api/v1/pit-report/{reportId}/employee/{employeeId}` с обновлёнными данными | HTTP 200 OK |
| 5 | Проверить тело ответа | Содержит: `message`, `report` |
| 6 | Проверить поле `message` | Содержит: "Данные сотрудника обновлены" |
| 7 | Проверить объект `report` | Обновлённая информация об отчёте |
| 8 | Проверить поле `incomeSum` | Увеличилось на сумму дополнительного дохода |
| 9 | Проверить количество записей в `employeeIncomeInfo` | Увеличилось на 1 |

---

## Пример тела запроса

```json
{
  "employeeId": "550e8400-e29b-41d4-a716-446655440001",
  "employeeIncomeInfo": [
    {
      "paymentCalculationMonth": 3,
      "paymentCalculationYear": 2026,
      "paymentCode": "2000",
      "paymentAmount": 50000,
      "deductionsInfo": [
        {
          "deductionCode": "501",
          "deductionAmount": 1400
        }
      ],
      "calculatedTaxAmount": 6318,
      "withholdTaxAmount": 6318,
      "paidTaxAmount": 0
    },
    {
      "paymentCalculationMonth": 2,
      "paymentCalculationYear": 2026,
      "paymentCode": "2012",
      "paymentAmount": 25000,
      "deductionsInfo": [],
      "calculatedTaxAmount": 3250,
      "withholdTaxAmount": 3250,
      "paidTaxAmount": 0
    }
  ]
}
```

---

## Ожидаемый результат

- HTTP статус код: **200 OK**
- Данные сотрудника успешно обновлены
- Добавлен дополнительный доход за другой период
- Суммы по отчёту пересчитаны

---

## Постусловия

- У сотрудника в отчёте появляется дополнительная запись о доходе
- Обновляются сводные суммы по отчёту

---

## Примечания

Тест проверяет возможность добавления нескольких доходов сотруднику за разные периоды. После редактирования необходимо повторно рассчитать НДФЛ.
