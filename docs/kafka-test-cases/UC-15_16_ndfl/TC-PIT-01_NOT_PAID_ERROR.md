# TC-PIT-01: Отчёт НДФЛ — не оплачен (ERROR)

**Use Case:** UC-15/16  
**Тип:** Negative  
**Kafka-топики:** `ausn.pit-report-in` → `ausn.pit-report-out`  
**Unit-тест:** `PitReportConsumerTest.processNotPaidRequest()`

---

## 📋 Предусловия

1. Налогоплательщик зарегистрирован на АУСН
2. Операция по расчёту НДФЛ существует в системе
3. Статус оплаты: **NOT_PAID**

## 🔧 Шаги

1. Отправить `PIT_REPORT` в `ausn.pit-report-in`
   - `id`: UUID запроса
   - `inn`: ИНН налогоплательщика
   - `amount`: 120.00
   - `paymentDate`: "2022-06-21"
   - `employees`: [] (пустой или с данными)
2. ausn-core обрабатывает запрос
3. Проверить статус оплаты
4. Если не оплачено → отправка `PIT_REPORT_RESULT` со статусом ERROR

## ✅ Ожидаемый результат

**PIT_REPORT_RESULT:**
```json
{
  "type": "PIT_REPORT_RESULT",
  "body": {
    "id": "<UUID из запроса>",
    "status": "ERROR",
    "errorCode": "NOT_PAID",
    "errorMessage": "Отчёт не оплачен",
    "statusChangedDate": "2022-06-20T10:00:00Z"
  }
}
```

**Критерии PASS:**
- ✅ Сообщение отправлено в `ausn.pit-report-out`
- ✅ `status` = ERROR
- ✅ `errorCode` = NOT_PAID
- ✅ `id` совпадает с запросом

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
    "calculatedTaxAmount": 535,
    "reorganizationInfo": null,
    "employees": []
  }
}
```

**Ожидаемый результат:**
```json
{
  "type": "PIT_REPORT_RESULT",
  "body": {
    "id": "8ab1c81c-6c69-4bf9-a1ae-fd4f9cbe0111",
    "status": "ERROR",
    "errorCode": "NOT_PAID",
    "statusChangedDate": "2022-06-20T10:00:00Z"
  }
}
```

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Kafka_Integration_Tests |
| **Файл** | `postman/AUSN_Kafka_Integration_Tests.postman_collection.json` |
| **Папка** | `UC-15_16_NDFL/Negative` |
| **Запрос** | `TC-PIT-01: PIT_REPORT → NOT_PAID (ERROR)` |
| **Match** | `exact` |

---

## 📝 Примечания

- Тест основан на unit-тесте `PitReportConsumerTest.processNotPaidRequest()`
- Проверяется базовый сценарий: отчёт не оплачен → немедленный ERROR
- Данные сотрудников не требуются (список пустой)
