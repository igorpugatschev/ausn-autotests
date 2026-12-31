# I02 — Обработка ошибки ФНС (отказ валидации)

## 📋 Метаданные
- **ID тест-кейса:** TC-KKT-I02
- **Компонент:** Front-Module + ausn-core
- **Сервис:** KktDetalizationService, FDReportRequestService, FDReportResultRequestService
- **Kafka-топики:** ausn.fd-report-in, ausn.fd-report-out
- **Таблицы БД:** kkt_detalization_requests, kkt_detalization_documents, fd_report_process
- **Приоритет:** 1 (Критичный)
- **Тип:** Integration / Negative
- **Статус:** Активно
- **Связанные задачи Jira:** PKAUSN-T10
- **Use Case:** UC-10

---

## 📖 Описание

Проверка обработки ошибки от ФНС при запросе детализации ККТ. ФНС возвращает отказ валидации (refusalToAccept), система должна корректно обработать ошибку и сохранить статус ERROR.

---

## 🎯 Условия тестирования

**Компоненты:**
- Front-Module (REST API, Kafka Producer/Consumer)
- ausn-core (Kafka Consumer/Producer, ФНС Integration)
- ФНС API (внешняя система)
- Базы данных (Front-Module, ausn-core)

**Kafka-топики:**
- `ausn.fd-report-in` — запросы от Front к Core
- `ausn.fd-report-out` — ответы от Core к Front (с ошибкой)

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
- requestId: `660f9511-f3ac-52e5-b827-557766551111`

**Проверки БД (Front-Module):**
```sql
SELECT id, status, request_sent_date
FROM kkt_detalization_requests
WHERE request_uid = '660f9511-f3ac-52e5-b827-557766551111';

-- Ожидаемо:
-- status = 'PROCESSING'
```

---

### Этап 2: Отправка в ausn-core (Kafka)

**Топик:** `ausn.fd-report-in`

**Ожидаемое сообщение:**
```json
{
  "type": "FD_REQUEST",
  "body": {
    "id": "660f9511-f3ac-52e5-b827-557766551111",
    "inn": "900000000031",
    "dateFrom": "2025-01-01",
    "dateTo": "2025-01-31",
    "kktRegId": "0001234567891234"
  }
}
```

---

### Этап 3: Обработка в ausn-core

**Проверки БД (ausn-core):**
```sql
SELECT status, outer_id, inn FROM fd_report_process 
WHERE outer_id = '660f9511-f3ac-52e5-b827-557766551111';

-- Ожидаемо:
-- status = 'INIT' → 'PROCESSING'
```

**Отправка запроса в ФНС:**
```java
PostFdRequest {
    inn: "900000000031",
    dateFrom: "2025-01-01",
    dateTo: "2025-01-31",
    kktRegId: "0001234567891234"
}
```

**Ответ ФНС (успешный):**
```java
PostFdResponse {
    requestId: 9876543210L
}
```

---

### Этап 4: Запрос результатов (по расписанию)

**@Scheduled задача:**
```yaml
jobs:
  fdReportResult:
    cron: "0 */5 * * * *"
```

**GetFdProcessingStatusRequest → ФНС:**
```java
GetFdProcessingStatusRequest {
    inn: "900000000031",
    requestId: 9876543210L
}
```

**Ответ ФНС (ОШИБКА):**
```java
GetFdProcessingStatusResponse {
    // Ошибка валидации
    error: {
        code: "INVALID_PERIOD",
        message: "Запрошенный период превышает допустимый лимит"
    }
}
```

**ИЛИ через ErrorReport:**
```java
ErrorReport {
    code: "INVALID_PERIOD",
    message: "Запрошенный период превышает допустимый лимит"
}
```

---

### Этап 5: Обработка ошибки в ausn-core

**FDReportService.saveErrorAndSendToKafka():**

**Проверки БД (ausn-core):**
```sql
SELECT status, refusal_to_accept 
FROM fd_report_process 
WHERE outer_id = '660f9511-f3ac-52e5-b827-557766551111';

-- Ожидаемо:
-- status = 'ERROR'
-- refusal_to_accept = '[{"code": "INVALID_PERIOD", "description": "Запрошенный период превышает допустимый лимит"}]'
```

---

### Этап 6: Отправка ошибки во Front-Module (Kafka)

**Топик:** `ausn.fd-report-out`

**Ожидаемое сообщение:**
```json
{
  "type": "FD_REPORT",
  "body": {
    "id": "660f9511-f3ac-52e5-b827-557766551111",
    "documentsCount": 0,
    "documentList": null,
    "refusalToAccept": [
      {
        "code": "INVALID_PERIOD",
        "description": "Запрошенный период превышает допустимый лимит"
      }
    ]
  }
}
```

---

### Этап 7: Обработка ошибки во Front-Module

**FdReportConsumer.consume() → KktDetalizationService.handleResponse()**

**Проверки БД (Front-Module):**
```sql
-- Проверка запроса
SELECT status, documents_count, request_complete_date, refusal_to_accept
FROM kkt_detalization_requests
WHERE request_uid = '660f9511-f3ac-52e5-b827-557766551111';

-- Ожидаемо:
-- status = 'ERROR'
-- documents_count = 0
-- request_complete_date IS NOT NULL
-- refusal_to_accept IS NOT NULL (JSON)

-- Проверка отсутствия документов
SELECT COUNT(*) FROM kkt_detalization_documents
WHERE kkt_detalization_id = (
    SELECT id FROM kkt_detalization_requests WHERE request_uid = '660f9511-f3ac-52e5-b827-557766551111'
);

-- Ожидаемо: 0 документов
```

**Содержимое refusal_to_accept (JSON):**
```json
[
  {
    "code": "INVALID_PERIOD",
    "description": "Запрошенный период превышает допустимый лимит"
  }
]
```

---

### Этап 8: Проверка через REST API

**GET карточки запроса:**
```http
GET /api/v1/kkt-detalization/660f9511-f3ac-52e5-b827-557766551111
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
    "requestId": "660f9511-f3ac-52e5-b827-557766551111",
    "documentList": []
  }
}
```

**GET списка запросов:**
```http
GET /api/v1/kkt-detalization?type=INCOMING
Authorization: Bearer test-tok...
```

**Ожидаемый результат:**
- Запрос присутствует в списке со статусом ERROR

---

## 📊 Контрольные точки

| Этап | Компонент | Проверка | Ожидаемый результат |
|------|-----------|----------|---------------------|
| 1 | Front-Module | POST /api/v1/kkt-detalization | 201 Created |
| 2 | Kafka | ausn.fd-report-in | Сообщение FD_REQUEST |
| 3 | ausn-core | fd_report_process | status = PROCESSING |
| 4 | ФНС | GetFdProcessingStatus | ErrorReport (INVALID_PERIOD) |
| 5 | ausn-core | fd_report_process | status = ERROR |
| 6 | Kafka | ausn.fd-report-out | Сообщение с refusalToAccept |
| 7 | Front-Module | kkt_detalization_requests | status = ERROR |
| 8 | Front-Module | kkt_detalization_documents | 0 документов |
| 9 | Front-Module | GET /api/v1/kkt-detalization/{id} | 200 OK, documentList = [] |

---

## 📋 Коды ошибок ФНС

| Код ошибки | Описание |
|------------|----------|
| `INVALID_PERIOD` | Запрошенный период превышает допустимый лимит |
| `INVALID_KKT_REGID` | Некорректный регистрационный номер ККТ |
| `TAXPAYER_NOT_FOUND` | Налогоплательщик не найден в ФНС |
| `NO_DATA_AVAILABLE` | Данные за запрошенный период отсутствуют |
| `TECHNICAL_ERROR` | Техническая ошибка на стороне ФНС |

---

## 📝 История изменений

| Дата | Задача Jira | Изменение |
|------|-------------|-----------|
| 2026-03-26 | PKAUSN-T10 | Создан файл тест-кейса |

---

## ℹ️ Примечания

- **refusalToAccept:** JSON массив с кодами ошибок
- **documentsCount:** 0 при ошибке
- **documentList:** null или пустой массив при ошибке
- **status:** ERROR (не PROCESSING)
- **requestCompleteDate:** Установлено при ошибке
