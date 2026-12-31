# TC-PIT-02: Отчёт НДФЛ — оплачен (SUCCESS)

**Use Case:** UC-15/16  
**Тип:** Positive  
**Kafka-топики:** `ausn.pit-report-in` → `ausn.pit-report-out`  
**Unit-тест:** `PitReportConsumerTest.processPaidRequest()`

---

## 📋 Предусловия

1. Налогоплательщик зарегистрирован на АУСН
2. Операция по расчёту НДФЛ существует в системе
3. Статус оплаты: **PAID**
4. WireMock настроен на успешный ответ ФНС

## 🔧 Шаги

1. Настроить WireMock сценарий для ФНС (2 шага):
   - Шаг 1: `post-employee-info` → информация о сотрудниках
   - Шаг 2: `post-pit-report` → подтверждение отчёта
2. Отправить `PIT_REPORT` в `ausn.pit-report-in`
   - `id`: UUID запроса
   - `inn`: ИНН налогоплательщика
   - `amount`: 120.00 (оплачено)
   - `paymentDate`: "2022-06-21"
   - `employees`: [сотрудник 1, сотрудник 2]
3. ausn-core создаёт запись в `pit_report_process` (статус: PROCESSING)
4. ausn-core запрашивает информацию о сотрудниках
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
    "employeesCount": 2,
    "totalTaxAmount": 535,
    "statusChangedDate": "2022-06-20T10:00:00Z"
  }
}
```

**Критерии PASS:**
- ✅ Первое сообщение: PROCESSING
- ✅ Второе сообщение: SUCCESS
- ✅ `employeesCount` = 2
- ✅ `totalTaxAmount` = 535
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
      },
      {
        "employeeInn": "8535234598",
        "snils": "987-654-321 00",
        "lastName": "Петров",
        "firstName": "Пётр",
        "patronymic": "Петрович",
        "birthdate": "1997-10-31",
        "citizenship": "RUSSIAN_FEDERATION",
        "gender": 1,
        "documentTypeCode": "21",
        "documentNumber": "3333222333",
        "taxpayerStatus": "1",
        "employeeIncomeInfo": [
          {
            "paymentCalculationMonth": 4,
            "paymentCalculationYear": 2022,
            "paymentCode": "1234",
            "paymentAmount": 1600.0,
            "calculatedTaxAmount": 177,
            "withholdTaxAmount": 177,
            "paidTaxAmount": 0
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
| **Запрос** | `TC-PIT-02: PIT_REPORT → PAID (SUCCESS)` |
| **Match** | `exact` |

---

## 📝 Примечания

- Тест основан на unit-тесте `PitReportConsumerTest.processPaidRequest()`
- Требуется WireMock для эмуляции ФНС
- Проверяется двухэтапный сценарий: PROCESSING → SUCCESS
