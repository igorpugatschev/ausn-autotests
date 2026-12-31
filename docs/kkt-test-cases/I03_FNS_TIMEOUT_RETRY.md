# I03 — Таймаут ФНС и повторные запросы (ожидание обработки)

## 📋 Метаданные
- **ID тест-кейса:** TC-KKT-I03
- **Компонент:** Front-Module + ausn-core
- **Сервис:** KktDetalizationService, FDReportRequestService, FDReportResultRequestService
- **Kafka-топики:** ausn.fd-report-in, ausn.fd-report-out
- **Таблицы БД:** kkt_detalization_requests, kkt_detalization_documents, fd_report_process
- **Приоритет:** 2 (Высокий)
- **Тип:** Integration / Boundary
- **Статус:** Активно
- **Связанные задачи Jira:** PKAUSN-T10
- **Use Case:** UC-10

---

## 📖 Описание

Проверка обработки ситуации, когда ФНС не возвращает результат обработки запроса в течение ожидаемого времени. Система должна повторно запрашивать статус обработки до получения результата или таймаута.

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

**Конфигурация:**
```yaml
jobs:
  fdReportResult:
    cron: "0 */5 * * * *"  # Каждые 5 минут
    batchSize: 20
    lockAtMostFor: "10m"
    lockAtLeastFor: "1m"
```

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
- requestId: `770a0622-g4bd-63f6-c938-668877662222`
- status: PROCESSING

---

### Этап 2: Обработка в ausn-core

**Проверки БД (ausn-core):**
```sql
SELECT status, request_id, created_date, updated_date
FROM fd_report_process
WHERE outer_id = '770a0622-g4bd-63f6-c938-668877662222';

-- Ожидаемо:
-- status = 'PROCESSING'
-- request_id = 5555666677L
```

---

### Этап 3: Первый запрос статуса (T+5 минут)

**@Scheduled задача запускается впервые:**

**GetFdProcessingStatusRequest → ФНС:**
```java
GetFdProcessingStatusRequest {
    inn: "900000000031",
    requestId: 5555666677L
}
```

**Ответ ФНС (документы ещё не готовы):**
```java
ErrorReport {
    code: "FISCAL_DOCUMENT_IN_PROGRESS",
    message: "Документы ещё не сформированы"
}
```

**Обработка в FDReportResultRequestService.saveErrorResult():**
```kotlin
if (result.code == FISCAL_DOCUMENT_IN_PROGRESS_CODE) {
    fdReportService.updateUpdatedDate(outerId)
}
```

**Проверки БД (ausn-core):**
```sql
SELECT status, updated_date 
FROM fd_report_process 
WHERE outer_id = '770a0622-g4bd-63f6-c938-668877662222';

-- Ожидаемо:
-- status = 'PROCESSING' (не изменился)
-- updated_date = NOW() (обновлено)
```

---

### Этап 4: Второй запрос статуса (T+10 минут)

**@Scheduled задача запускается второй раз:**

**GetFdProcessingStatusRequest → ФНС:**

**Ответ ФНС (документы всё ещё не готовы):**
```java
ErrorReport {
    code: "FISCAL_DOCUMENT_IN_PROGRESS",
    message: "Документы ещё не сформированы"
}
```

**Проверки БД (ausn-core):**
```sql
SELECT status, updated_date 
FROM fd_report_process 
WHERE outer_id = '770a0622-g4bd-63f6-c938-668877662222';

-- Ожидаемо:
-- status = 'PROCESSING'
-- updated_date = NOW() (снова обновлено)
```

---

### Этап 5: Третий запрос статуса (T+15 минут) — УСПЕХ

**@Scheduled задача запускается третий раз:**

**GetFdProcessingStatusRequest → ФНС:**

**Ответ ФНС (документы готовы):**
```java
GetFdProcessingStatusResponse {
    documentsCount: 2,
    documentList: [
        FiscalDocument {
            fdNum: "201",
            fnNum: "9999999901234567",
            kktRegId: "0001234567891234",
            date: "2025-01-10T11:20:00",
            sum: 3000.00,
            taxBaseAmount: 2500.00
        },
        FiscalDocument {
            fdNum: "202",
            fnNum: "9999999901234567",
            kktRegId: "0001234567891234",
            date: "2025-01-20T15:45:00",
            sum: 1500.00,
            taxBaseAmount: 1200.00
        }
    ]
}
```

**Обработка успеха:**
```kotlin
fdReportService.completeProcess(outerId)
// status = COMPLETED
```

**Проверки БД (ausn-core):**
```sql
SELECT status, updated_date 
FROM fd_report_process 
WHERE outer_id = '770a0622-g4bd-63f6-c938-668877662222';

-- Ожидаемо:
-- status = 'COMPLETED'
```

---

### Этап 6: Отправка результата во Front-Module (Kafka)

**Топик:** `ausn.fd-report-out`

**Ожидаемое сообщение:**
```json
{
  "type": "FD_REPORT",
  "body": {
    "id": "770a0622-g4bd-63f6-c938-668877662222",
    "documentsCount": 2,
    "documentList": [
      {
        "fdNum": "201",
        "fnNum": "9999999901234567",
        "kktRegId": "0001234567891234",
        "date": "2025-01-10T11:20:00",
        "sum": 3000.00,
        "taxBaseAmount": 2500.00
      },
      {
        "fdNum": "202",
        "fnNum": "9999999901234567",
        "kktRegId": "0001234567891234",
        "date": "2025-01-20T15:45:00",
        "sum": 1500.00,
        "taxBaseAmount": 1200.00
      }
    ],
    "refusalToAccept": null
  }
}
```

---

### Этап 7: Обработка результата во Front-Module

**Проверки БД (Front-Module):**
```sql
-- Проверка запроса
SELECT status, documents_count, request_sent_date, request_complete_date
FROM kkt_detalization_requests
WHERE request_uid = '770a0622-g4bd-63f6-c938-668877662222';

-- Ожидаемо:
-- status = 'COMPLETED'
-- documents_count = 2
-- request_complete_date IS NOT NULL

-- Проверка документов
SELECT COUNT(*) FROM kkt_detalization_documents
WHERE kkt_detalization_id = (
    SELECT id FROM kkt_detalization_requests WHERE request_uid = '770a0622-g4bd-63f6-c938-668877662222'
);

-- Ожидаемо: 2 документа
```

---

## 📊 Временная шкала

| Время | Событие | Статус |
|-------|---------|--------|
| T+0 | Создание запроса (POST) | PROCESSING |
| T+0 | Отправка в ausn-core (Kafka) | - |
| T+0 | PostFdRequest → ФНС | - |
| T+0 | PostFdResponse ← ФНС | requestId получен |
| T+5 мин | Первый запрос статуса | FISCAL_DOCUMENT_IN_PROGRESS |
| T+10 мин | Второй запрос статуса | FISCAL_DOCUMENT_IN_PROGRESS |
| T+15 мин | Третий запрос статуса | УСПЕХ (2 документа) |
| T+15 мин | Отправка результата во Front | COMPLETED |

---

## 📋 Контрольные точки

| Этап | Компонент | Проверка | Ожидаемый результат |
|------|-----------|----------|---------------------|
| 1 | Front-Module | POST /api/v1/kkt-detalization | 201 Created |
| 2 | ausn-core | fd_report_process | status = PROCESSING |
| 3 | ФНС | Запрос 1 (T+5 мин) | FISCAL_DOCUMENT_IN_PROGRESS |
| 4 | ausn-core | updated_date | Обновляется |
| 5 | ФНС | Запрос 2 (T+10 мин) | FISCAL_DOCUMENT_IN_PROGRESS |
| 6 | ФНС | Запрос 3 (T+15 мин) | УСПЕХ (документы) |
| 7 | ausn-core | fd_report_process | status = COMPLETED |
| 8 | Kafka | ausn.fd-report-out | Сообщение FD_REPORT |
| 9 | Front-Module | kkt_detalization_requests | status = COMPLETED |
| 10 | Front-Module | kkt_detalization_documents | 2 документа |

---

## 📝 Сценарии таймаута

### Сценарий A: Успех после 3 попыток (описан выше)

- T+5 мин: FISCAL_DOCUMENT_IN_PROGRESS
- T+10 мин: FISCAL_DOCUMENT_IN_PROGRESS
- T+15 мин: УСПЕХ

### Сценарий B: Таймаут после N попыток

- T+5 мин: FISCAL_DOCUMENT_IN_PROGRESS
- T+10 мин: FISCAL_DOCUMENT_IN_PROGRESS
- ...
- T+30 мин: FISCAL_DOCUMENT_IN_PROGRESS
- T+35 мин: ERROR (таймаут)

**Ожидаемое поведение:**
- После N попыток (настраивается) статус меняется на ERROR
- refusalToAccept: "TIMEOUT: ФНС не вернул результат в течение N минут"

### Сценарий C: Мгновенный успех

- T+5 мин: УСПЕХ (документы готовы)

**Ожидаемое поведение:**
- Запрос завершается после первой попытки
- status = COMPLETED

---

## 📝 История изменений

| Дата | Задача Jira | Изменение |
|------|-------------|-----------|
| 2026-03-26 | PKAUSN-T10 | Создан файл тест-кейса |

---

## ℹ️ Примечания

- **FISCAL_DOCUMENT_IN_PROGRESS:** Специальный код, не считается ошибкой
- **updated_date:** Обновляется при каждом FISCAL_DOCUMENT_IN_PROGRESS
- **cron:** Запускается каждые 5 минут
- **lockAtMostFor:** 10 минут (макс. время выполнения задачи)
- **batchSize:** 20 процессов за один запуск
- **Таймаут:** Настраиваемый параметр (рекомендуется 30 минут)
