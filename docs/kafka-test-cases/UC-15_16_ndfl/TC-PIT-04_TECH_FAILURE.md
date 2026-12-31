# TC-PIT-04: Отчёт НДФЛ — технический сбой (без дубля)

**Use Case:** UC-15/16  
**Тип:** Negative  
**Kafka-топики:** `ausn.pit-report-in` → `ausn.pit-report-out`  
**Unit-тест:** `PitReportConsumerTest.processPaidRequestTechFailure_shouldNotSendSecondKafkaMessage()`

---

## 📋 Предусловия

1. Налогоплательщик зарегистрирован на АУСН
2. Операция по расчёту НДФЛ существует в системе
3. Статус оплаты: **PAID**
4. WireMock настроен на **технический сбой** (500 Error)

## 🔧 Шаги

1. Настроить WireMock сценарий для ФНС:
   - Шаг 1: `post-employee-info` → **500 Internal Server Error**
2. Отправить `PIT_REPORT` в `ausn.pit-report-in`
   - `id`: UUID запроса
   - `inn`: ИНН налогоплательщика
   - `amount`: 120.00 (оплачено)
   - `paymentDate`: "2022-06-21"
   - `employees`: [сотрудник 1]
3. ausn-core создаёт запись в `pit_report_process` (статус: PROCESSING)
4. ausn-core пытается запросить информацию о сотрудниках → **500 Error**
5. ausn-core **не должен** отправлять второе сообщение в Kafka
6. Проверить, что в `ausn.pit-report-out` только **одно** сообщение (PROCESSING)

## ✅ Ожидаемый результат

**Сообщение в Kafka (только одно):**
```json
{
  "type": "PIT_REPORT_RESULT",
  "body": {
    "id": "8ab1c81c-6c69-4bf9-a1ae-fd4f9cbe0111",
    "status": "PROCESSING",
    "statusChangedDate": "2022-06-20T10:00:00Z"
  }
}
```

**Критерии PASS:**
- ✅ Отправлено **только одно** сообщение в Kafka
- ✅ `status` = PROCESSING
- ✅ **Нет повторной отправки** после сбоя
- ✅ Ошибка ФНС залогирована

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

**WireMock сценарий:**
```json
{
  "request": {
    "method": "POST",
    "urlPath": "/api/employee-info"
  },
  "response": {
    "status": 500,
    "body": "Internal Server Error"
  }
}
```

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Kafka_Integration_Tests |
| **Файл** | `postman/AUSN_Kafka_Integration_Tests.postman_collection.json` |
| **Папка** | `UC-15_16_NDFL/Negative` |
| **Запрос** | `TC-PIT-04: PIT_REPORT → TECH_FAILURE (без дубля)` |
| **Match** | `exact` |

---

## 📝 Примечания

- Тест основан на unit-тесте `PitReportConsumerTest.processPaidRequestTechFailure_shouldNotSendSecondKafkaMessage()`
- Критично: **не должно быть дубля** сообщения после сбоя
- Проверяется устойчивость системы к техническим сбоям ФНС
