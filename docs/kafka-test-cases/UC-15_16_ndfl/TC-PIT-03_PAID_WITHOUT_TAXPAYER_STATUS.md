# TC-PIT-03: Отчёт НДФЛ — оплачен без статуса налогоплательщика

**Use Case:** UC-15/16  
**Тип:** Positive  
**Kafka-топики:** `ausn.pit-report-in` → `ausn.pit-report-out`  
**Unit-тест:** `PitReportConsumerTest.processPaidRequestWithoutTaxpayerStatus()`

---

## 📋 Предусловия

1. Налогоплательщик **НЕ зарегистрирован** на АУСН (или статус отсутствует)
2. Операция по расчёту НДФЛ существует в системе
3. Статус оплаты: **PAID**
4. WireMock настроен на успешный ответ ФНС

## 🔧 Шаги

1. Настроить WireMock сценарий для ФНС (2 шага):
   - Шаг 1: `post-employee-info` → информация о сотрудниках
   - Шаг 2: `post-pit-report` → подтверждение отчёта
2. Отправить `PIT_REPORT` в `ausn.pit-report-in`
   - `id`: UUID запроса
   - `inn`: ИНН налогоплательщика (без статуса)
   - `amount`: 120.00 (оплачено)
   - `paymentDate`: "2022-06-21"
   - `employees`: [сотрудник 1]
3. ausn-core создаёт запись в `pit_report_process` (статус: PROCESSING)
4. ausn-core запрашивает информацию о сотрудниках (без проверки статуса НП)
5. ausn-core формирует отчёт
6. Отправка `PIT_REPORT_RESULT` со статусом SUCCESS

## ✅ Ожидаемый результат

**Промежуточный результат (PROCESSING):**
```json
{
  "type": "PIT_REPORT_RESULT",
  "body": {
    "id": "<UUID>",
    "status": "PROCESSING",
    "statusChangedDate": "2022-06-20T10:00:00Z"
  }
}
```

**Финальный результат (SUCCESS):**
```json
{
  "type": "PIT_REPORT_RESULT",
  "body": {
    "id": "8ab1c81c-6c69-4bf9-a1ae-fd4f9cbe0111",
    "status": "SUCCESS",
    "employeesCount": 1,
    "totalTaxAmount": 179,
    "statusChangedDate": "2022-06-20T10:00:00Z"
  }
}
```

**Критерии PASS:**
- ✅ Первое сообщение: PROCESSING
- ✅ Второе сообщение: SUCCESS
- ✅ `employeesCount` = 1
- ✅ `totalTaxAmount` = 179
- ✅ `id` совпадает с запросом
- ✅ Обработка прошла **без проверки статуса налогоплательщика**

## 📎 Тестовые данные

**Входящее сообщение:**
```json
{
  "type": "PIT_REPORT",
  "body": {
    "id": "8ab1c81c-6c69-4bf9-a1ae-fd4f9cbe0111",
    "lastModifiedDate": "2022-06-20T10:00:00+00:00",
    "bankOperationId": "test",
    "paymentDate": "2022-06-21",
    "inn": "5192811023",
    "amount": 120.0,
    "calculatedTaxAmount": 179,
    "reorganizationInfo": null,
    "employees": [
      {
        "employeeInn": "7397811023",
        "snils": "123-456-789 00",
        "lastName": "Иванов",
        "firstName": "Иван",
        "patronymic": "Иванович",
        "birthdate": "1998-01-14",
        "citizenship": "RUSSIAN_FEDERATION",
        "gender": 1,
        "documentTypeCode": "21",
        "documentNumber": "2222111222",
        "taxpayerStatus": "1",
        "employeeIncomeInfo": [
          {
            "paymentCalculationMonth": 4,
            "paymentCalculationYear": 2022,
            "paymentCode": "1234",
            "paymentAmount": 1500.0,
            "calculatedTaxAmount": 179,
            "withholdTaxAmount": 179,
            "paidTaxAmount": 179
          }
        ]
      }
    ]
  }
}
```

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Kafka_Integration_Tests |
| **Файл** | `postman/AUSN_Kafka_Integration_Tests.postman_collection.json` |
| **Папка** | `UC-15_16_NDFL/Positive` |
| **Запрос** | `TC-PIT-03: PIT_REPORT → PAID (без статуса НП)` |
| **Match** | `exact` |

---

## 📝 Примечания

- Тест основан на unit-тесте `PitReportConsumerTest.processPaidRequestWithoutTaxpayerStatus()`
- Проверяется сценарий, когда статус налогоплательщика отсутствует
- Система должна обработать отчёт **без ошибки**
