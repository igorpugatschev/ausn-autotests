# I01 — Полный цикл обработки запроса с документами (успешный сценарий)

## 📋 Метаданные
- **ID тест-кейса:** TC-KKT-I01
- **Компонент:** Front-Module + ausn-core
- **Сервис:** KktDetalizationService, FDReportRequestService, FDReportResultRequestService
- **Kafka-топики:** ausn.fd-report-in, ausn.fd-report-out
- **Таблицы БД:** kkt_detalization_requests, kkt_detalization_documents, fd_report_process
- **Приоритет:** 1 (Критичный)
- **Тип:** Integration / E2E
- **Статус:** Активно
- **Связанные задачи Jira:** PKAUSN-T10
- **Use Case:** UC-10

---

## 📖 Описание

Проверка полного цикла обработки запроса на детализацию ККТ: от создания запроса через REST API до сохранения документов в БД после получения ответа от ФНС.

---

## 🎯 Условия тестирования

**Компоненты:**
- Front-Module (REST API, Kafka Producer/Consumer)
- ausn-core (Kafka Consumer/Producer, ФНС Integration)
- ФНС API (внешняя система)
- Базы данных (Front-Module, ausn-core)

**Kafka-топики:**
- `ausn.fd-report-in` — запросы от Front к Core
- `ausn.fd-report-out` — ответы от Core к Front

**Время выполнения:** 5-10 минут (ожидание обработки ФНС)

---

## 🧪 Сценарий теста

### Этап 1: Создание запроса (Front-Module)

**Шаг 1.1: POST запрос на создание**

**Входные данные:**
```http
POST /api/v1/kkt-detalization
Authorization: Bearer test-tok...
X-INN: 900000000031

{
  "startDate": "2025-01-01",
  "endDate": "2025-01-31",
  "kktRegId": "0001234567891234"
}
```

**Ожидаемый результат:**
- HTTP 201 Created
- requestId: `550e8400-e29b-41d4-a716-446655440000`

**Тело ответа:**
```json
{
  "message": "Запрос на детализацию отправлен",
  "result": [
    {
      "requestId": "550e8400-e29b-41d4-a716-446655440000",
      "status": "PROCESSING",
      "name": "Детализация по ККТ за 2025-01-01 - 2025-01-31"
    }
  ]
}
```

**Проверки БД (Front-Module):**
```sql
SELECT id, status, request_sent_date, request_complete_date, documents_count
FROM kkt_detalization_requests
WHERE request_uid = '550e8400-e29b-41d4-a716-446655440000';

-- Ожидаемо:
-- status = 'PROCESSING'
-- request_sent_date IS NOT NULL
-- request_complete_date IS NULL
-- documents_count IS NULL
```

---

### Этап 2: Отправка в ausn-core (Kafka)

**Шаг 2.1: Проверка Kafka-сообщения**

**Топик:** `ausn.fd-report-in`

**Ожидаемое сообщение:**
```json
{
  "type": "FD_REQUEST",
  "body": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "inn": "900000000031",
    "dateFrom": "2025-01-01",
    "dateTo": "2025-01-31",
    "kktRegId": "0001234567891234",
    "operationTaxbaseCode": null
  }
}
```

**Проверки:**
- Сообщение доставлено в топик `ausn.fd-report-in`
- Все поля соответствуют запросу

---

### Этап 3: Обработка в ausn-core

**Шаг 3.1: FDReportConsumer получает сообщение**

**Проверки БД (ausn-core):**
```sql
SELECT id, inn, outer_id, status, request_id, created_date, updated_date
FROM fd_report_process
WHERE outer_id = '550e8400-e29b-41d4-a716-446655440000';

-- Ожидаемо:
-- status = 'INIT' → 'PROCESSING'
-- inn = '900000000031'
```

**Шаг 3.2: Отправка запроса в ФНС**

**JAXB PostFdRequest:**
```java
PostFdRequest {
    inn: "900000000031",
    dateFrom: "2025-01-01",
    dateTo: "2025-01-31",
    kktRegId: "0001234567891234",
    operationTaxbaseCode: null
}
```

**Ожидаемый ответ ФНС:**
```java
PostFdResponse {
    requestId: 9000000002L
}
```

**Проверки БД:**
```sql
SELECT request_id, status FROM fd_report_process 
WHERE outer_id = '550e8400-e29b-41d4-a716-446655440000';

-- Ожидаемо:
-- request_id = 9000000002
-- status = 'PROCESSING'
```

---

### Этап 4: Запрос результатов (по расписанию)

**Шаг 4.1: @Scheduled задача**

**Конфигурация:**
```yaml
jobs:
  fdReportResult:
    cron: "0 */5 * * * *"  # Каждые 5 минут
    batchSize: 20
```

**Шаг 4.2: GetFdProcessingStatusRequest → ФНС**

**Запрос:**
```java
GetFdProcessingStatusRequest {
    inn: "900000000031",
    requestId: 9000000002L
}
```

**Ответ ФНС:**
```java
GetFdProcessingStatusResponse {
    documentsCount: 3,
    documentList: [
        FiscalDocument {
            fdNum: "123",
            fnNum: "9999999901234567",
            kktRegId: "0001234567891234",
            date: "2025-01-05T14:30:00",
            sum: 1500.00,
            taxBaseAmount: 1200.00
        },
        FiscalDocument {
            fdNum: "124",
            fnNum: "9999999901234567",
            kktRegId: "0001234567891234",
            date: "2025-01-10T09:15:00",
            sum: 2500.00,
            taxBaseAmount: 2000.00
        },
        FiscalDocument {
            fdNum: "125",
            fnNum: "9999999901234567",
            kktRegId: "0001234567891234",
            date: "2025-01-15T16:45:00",
            sum: 800.00,
            taxBaseAmount: 650.00
        }
    ]
}
```

**Проверки БД (ausn-core):**
```sql
SELECT status FROM fd_report_process 
WHERE outer_id = '550e8400-e29b-41d4-a716-446655440000';

-- Ожидаемо: status = 'COMPLETED'
```

---

### Этап 5: Отправка результата во Front-Module (Kafka)

**Шаг 5.1: FDReportProducer.send()**

**Топик:** `ausn.fd-report-out`

**Ожидаемое сообщение:**
```json
{
  "type": "FD_REPORT",
  "body": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "documentsCount": 3,
    "documentList": [
      {
        "fdNum": "123",
        "fnNum": "9999999901234567",
        "kktRegId": "0001234567891234",
        "date": "2025-01-05T14:30:00",
        "sum": 1500.00,
        "taxBaseAmount": 1200.00
      },
      {
        "fdNum": "124",
        "fnNum": "9999999901234567",
        "kktRegId": "0001234567891234",
        "date": "2025-01-10T09:15:00",
        "sum": 2500.00,
        "taxBaseAmount": 2000.00
      },
      {
        "fdNum": "125",
        "fnNum": "9999999901234567",
        "kktRegId": "0001234567891234",
        "date": "2025-01-15T16:45:00",
        "sum": 800.00,
        "taxBaseAmount": 650.00
      }
    ],
    "refusalToAccept": null
  }
}
```

---

### Этап 6: Обработка ответа во Front-Module

**Шаг 6.1: FdReportConsumer.consume()**

**Проверки БД (Front-Module):**
```sql
-- Проверка запроса
SELECT status, documents_count, request_complete_date, refusal_to_accept
FROM kkt_detalization_requests
WHERE request_uid = '550e8400-e29b-41d4-a716-446655440000';

-- Ожидаемо:
-- status = 'COMPLETED'
-- documents_count = 3
-- request_complete_date IS NOT NULL
-- refusal_to_accept IS NULL

-- Проверка документов
SELECT fiscal_document_number, fiscal_storage_number, kkt_reg_id, date_time, sum, tax_base_amount
FROM kkt_detalization_documents
WHERE kkt_detalization_id = (
    SELECT id FROM kkt_detalization_requests WHERE request_uid = '550e8400-e29b-41d4-a716-446655440000'
);

-- Ожидаемо: 3 записи
-- (123, 9999999901234567, 0001234567891234, 2025-01-05 14:30:00, 1500.00, 1200.00)
-- (124, 9999999901234567, 0001234567891234, 2025-01-10 09:15:00, 2500.00, 2000.00)
-- (125, 9999999901234567, 0001234567891234, 2025-01-15 16:45:00, 800.00, 650.00)
```

---

### Этап 7: Проверка через REST API

**Шаг 7.1: GET карточки запроса**

**Входные данные:**
```http
GET /api/v1/kkt-detalization/550e8400-e29b-41d4-a716-446655440000
Authorization: Bearer test-tok...
X-INN: 900000000031
```

**Ожидаемый результат:**
- HTTP 200 OK

**Тело ответа:**
```json
{
  "reportKKT": {
    "name": "Запрос за 2025-01-01 - 2025-01-31",
    "requestId": "550e8400-e29b-41d4-a716-446655440000",
    "documentList": [
      {
        "fdNum": "123",
        "fnNum": "9999999901234567",
        "kktRegId": "0001234567891234",
        "date": "05.01.2025 14:30",
        "sum": 1500.00,
        "taxBaseAmount": 1200.00
      },
      {
        "fdNum": "124",
        "fnNum": "9999999901234567",
        "kktRegId": "0001234567891234",
        "date": "10.01.2025 09:15",
        "sum": 2500.00,
        "taxBaseAmount": 2000.00
      },
      {
        "fdNum": "125",
        "fnNum": "9999999901234567",
        "kktRegId": "0001234567891234",
        "date": "15.01.2025 16:45",
        "sum": 800.00,
        "taxBaseAmount": 650.00
      }
    ]
  }
}
```

---

## 📊 Контрольные точки

| Этап | Компонент | Проверка | Ожидаемый результат |
|------|-----------|----------|---------------------|
| 1 | Front-Module | POST /api/v1/kkt-detalization | 201 Created |
| 2 | Kafka | ausn.fd-report-in | Сообщение FD_REQUEST |
| 3 | ausn-core | fd_report_process | status = PROCESSING |
| 4 | ФНС | PostFdRequest → Response | requestId = 9000000002 |
| 5 | ausn-core | @Scheduled задача | GetFdProcessingStatus |
| 6 | Kafka | ausn.fd-report-out | Сообщение FD_REPORT |
| 7 | Front-Module | kkt_detalization_requests | status = COMPLETED |
| 8 | Front-Module | kkt_detalization_documents | 3 документа |
| 9 | Front-Module | GET /api/v1/kkt-detalization/{id} | 200 OK с документами |

---

## 📝 История изменений

| Дата | Задача Jira | Изменение |
|------|-------------|-----------|
| 2026-03-26 | PKAUSN-T10 | Создан файл тест-кейса |

---

## ℹ️ Примечания

- **Время выполнения:** 5-10 минут (ожидание обработки ФНС)
- **@Scheduled:** Запускается каждые 5 минут (cron: `0 */5 * * * *`)
- **Kafka:** 2 сообщения (FD_REQUEST → FD_REPORT)
- **БД:** 3 таблицы задействованы (requests, documents, fd_report_process)
- **Документы:** 3 фискальных документа с корректными суммами
