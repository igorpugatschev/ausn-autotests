# P01 — Успешное создание запроса детализации ККТ (базовый сценарий)

## 📋 Метаданные
- **ID тест-кейса:** TC-KKT-P01
- **Компонент:** Front-Module
- **Сервис:** KktDetalizationService
- **Kafka-топики:** ausn.fd-report-in, ausn.fd-report-out
- **Таблицы БД:** kkt_detalization_requests, kkt_detalization_documents
- **Приоритет:** 1 (Критичный)
- **Тип:** Positive
- **Статус:** Активно
- **Связанные задачи Jira:** PKAUSN-T10
- **Use Case:** UC-10

---

## 📖 Описание

Проверка успешного создания запроса на детализацию чеков ККТ за указанный период в пределах одного календарного месяца. Базовый позитивный сценарий.

---

## 🎯 Условия тестирования

**REST API:**
- Endpoint: `POST /api/v1/kkt-detalization`
- Метод авторизации: Bearer Token (JWT)
- Content-Type: `application/json`

**Предусловия:**
- Налогоплательщик зарегистрирован на АУСН (статус: ACTIVE)
- Пользователь авторизован (токен действителен)
- Период запроса в пределах одного календарного месяца
- У налогоплательщика есть привязанная ККТ

---

## 🧪 Примеры тест-кейсов

### Кейс P1: Базовый сценарий — ИП, полный месяц

**Входные данные:**
```json
{
  "operationTaxBaseCode": null,
  "startDate": "2025-01-01",
  "endDate": "2025-01-31",
  "kktRegId": "0001234567891234"
}
```

**Заголовки запроса:**
```
Authorization: Bearer test-token-00090000000000000000000000000000000000000000000000000
Content-Type: application/json
X-INN: 900000000031
```

**Ожидаемый результат:**
- HTTP 201 Created
- status: PROCESSING
- requestId: UUID формат

**Тело ответа:**
```json
{
  "message": "Запрос на детализацию отправлен",
  "result": [
    {
      "requestId": "550e8400-e29b-41d4-a716-446655440000",
      "kktRegId": "0001234567891234",
      "name": "Детализация по ККТ за 2025-01-01 - 2025-01-31",
      "status": "PROCESSING",
      "refusalToAccept": null,
      "requestSentDate": "2025-01-15T10:30:00",
      "requestCompleteDate": null,
      "documentsCount": null
    }
  ]
}
```

**Проверки БД:**
```sql
SELECT * FROM kkt_detalization_requests 
WHERE request_uid = '550e8400-e29b-41d4-a716-446655440000';

-- Ожидаемо:
-- status = 'PROCESSING'
-- request_sent_date IS NOT NULL
-- request_complete_date IS NULL
-- documents_count IS NULL
```

**Проверки Kafka:**
```json
// Топик: ausn.fd-report-in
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

---

### Кейс P2: ЮЛ, запрос за конкретную неделю

**Входные данные:**
```json
{
  "operationTaxBaseCode": null,
  "startDate": "2025-02-01",
  "endDate": "2025-02-07",
  "kktRegId": "0009876543219876"
}
```

**Заголовки запроса:**
```
Authorization: Bearer test-tok...
Content-Type: application/json
X-INN: 9000000027
```

**Ожидаемый результат:**
- HTTP 201 Created
- status: PROCESSING
- requestId: UUID формат

**Тело ответа:**
```json
{
  "message": "Запрос на детализацию отправлен",
  "result": [
    {
      "requestId": "660f9511-f3ac-52e5-b827-557766551111",
      "kktRegId": "0009876543219876",
      "name": "Детализация по ККТ за 2025-02-01 - 2025-02-07",
      "status": "PROCESSING",
      "refusalToAccept": null,
      "requestSentDate": "2025-02-10T14:20:00",
      "requestCompleteDate": null,
      "documentsCount": null
    }
  ]
}
```

---

### Кейс P3: Запрос с operationTaxBaseCode (фильтрация по объекту налогообложения)

**Входные данные:**
```json
{
  "operationTaxBaseCode": "1",
  "startDate": "2025-03-01",
  "endDate": "2025-03-31",
  "kktRegId": "0001234567891234"
}
```

**Ожидаемый результат:**
- HTTP 201 Created
- operationTaxBaseCode сохранён в БД

**Проверки БД:**
```sql
SELECT operation_taxbase_code FROM kkt_detalization_requests 
WHERE request_uid = '...';

-- Ожидаемо: operation_taxbase_code = '1'
```

---

### Кейс P4: Несколько запросов подряд (идемпотентность)

**Входные данные (3 одинаковых запроса):**
```json
{
  "operationTaxBaseCode": null,
  "startDate": "2025-04-01",
  "endDate": "2025-04-30",
  "kktRegId": "0001234567891234"
}
```

**Ожидаемый результат:**
- Запрос 1: HTTP 201 Created, requestId = UUID-1
- Запрос 2: HTTP 201 Created, requestId = UUID-2 (новый)
- Запрос 3: HTTP 201 Created, requestId = UUID-3 (новый)

**Примечание:** Система позволяет создавать несколько запросов на один период (не блокируется)

---

### Кейс P5: Запрос на последний день месяца

**Входные данные:**
```json
{
  "operationTaxBaseCode": null,
  "startDate": "2025-01-31",
  "endDate": "2025-01-31",
  "kktRegId": "0001234567891234"
}
```

**Ожидаемый результат:**
- HTTP 201 Created
- status: PROCESSING

---

### Кейс P6: Запрос на первый день месяца

**Входные данные:**
```json
{
  "operationTaxBaseCode": null,
  "startDate": "2025-06-01",
  "endDate": "2025-06-01",
  "kktRegId": "0001234567891234"
}
```

**Ожидаемый результат:**
- HTTP 201 Created
- status: PROCESSING

---

### Кейс P7: Запрос в феврале (28 дней)

**Входные данные:**
```json
{
  "operationTaxBaseCode": null,
  "startDate": "2025-02-01",
  "endDate": "2025-02-28",
  "kktRegId": "0001234567891234"
}
```

**Ожидаемый результат:**
- HTTP 201 Created
- status: PROCESSING

---

### Кейс P8: Запрос в високосном феврале (29 дней)

**Входные данные:**
```json
{
  "operationTaxBaseCode": null,
  "startDate": "2024-02-01",
  "endDate": "2024-02-29",
  "kktRegId": "0001234567891234"
}
```

**Ожидаемый результат:**
- HTTP 201 Created
- status: PROCESSING

---

### Кейс P9: Запрос с разными ККТ (несколько РН ККТ)

**Входные данные (запрос 1):**
```json
{
  "kktRegId": "0001112223334445",
  "startDate": "2025-05-01",
  "endDate": "2025-05-31"
}
```

**Входные данные (запрос 2):**
```json
{
  "kktRegId": "0005556667778889",
  "startDate": "2025-05-01",
  "endDate": "2025-05-31"
}
```

**Ожидаемый результат:**
- Оба запроса: HTTP 201 Created
- Разные requestId
- Разные kktRegId в ответе

---

### Кейс P10: Повторный запрос после завершения предыдущего

**Предусловия:**
- Существует завершённый запрос (status = COMPLETED) за период 2025-01-01 — 2025-01-31

**Входные данные:**
```json
{
  "kktRegId": "0001234567891234",
  "startDate": "2025-01-01",
  "endDate": "2025-01-31"
}
```

**Ожидаемый результат:**
- HTTP 201 Created
- status: PROCESSING (новый запрос)
- В списке результатов: 2 запроса на один период (старый COMPLETED + новый PROCESSING)

---

## 📊 Сводная таблица кейсов

| Кейс | Описание | Период | Ожидаемый HTTP | Статус |
|------|----------|--------|----------------|--------|
| P1 | Базовый сценарий, ИП | 2025-01-01 — 2025-01-31 | 201 | ✅ |
| P2 | ЮЛ, неделя | 2025-02-01 — 2025-02-07 | 201 | ✅ |
| P3 | С operationTaxBaseCode | 2025-03-01 — 2025-03-31 | 201 | ✅ |
| P4 | Несколько запросов подряд | 2025-04-01 — 2025-04-30 | 201 (x3) | ✅ |
| P5 | Последний день месяца | 2025-01-31 — 2025-01-31 | 201 | ✅ |
| P6 | Первый день месяца | 2025-06-01 — 2025-06-01 | 201 | ✅ |
| P7 | Февраль (28 дней) | 2025-02-01 — 2025-02-28 | 201 | ✅ |
| P8 | Високосный февраль | 2024-02-01 — 2024-02-29 | 201 | ✅ |
| P9 | Разные ККТ | 2025-05-01 — 2025-05-31 | 201 (x2) | ✅ |
| P10 | Повторный после COMPLETED | 2025-01-01 — 2025-01-31 | 201 | ✅ |

---

## 📝 История изменений

| Дата | Задача Jira | Изменение |
|------|-------------|-----------|
| 2026-03-26 | PKAUSN-T10 | Создан файл тест-кейса |

---

## ℹ️ Примечания

- **Важно:** Все запросы должны быть в пределах одного календарного месяца
- **Асинхронность:** Результат обработки доступен через 5-10 минут
- **Kafka:** Сообщение отправляется в топик `ausn.fd-report-in` сразу после создания запроса
- **БД:** Запись создаётся со статусом PROCESSING до получения ответа от ФНС
