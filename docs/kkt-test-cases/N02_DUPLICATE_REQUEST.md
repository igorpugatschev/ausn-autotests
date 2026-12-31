# N02 — Дубликат запроса (Conflict)

## 📋 Метаданные
- **ID тест-кейса:** TC-KKT-N02
- **Компонент:** Front-Module
- **Сервис:** KktDetalizationService
- **Таблицы БД:** kkt_detalization_requests
- **Приоритет:** 1 (Критичный)
- **Тип:** Negative / Conflict
- **Статус:** Активно
- **Связанные задачи Jira:** PKAUSN-T10
- **Use Case:** UC-10

---

## 📖 Описание

Проверка обработки дубликата запроса на детализацию ККТ. Система должна отклонять запросы, если аналогичный запрос уже находится в обработке (status = PROCESSING).

---

## 🎯 Условия тестирования

**REST API:**
- Endpoint: `POST /api/v1/kkt-detalization`
- Метод авторизации: Bearer Token (JWT)

**Правило проверки дубликатов:**
```kotlin
val hasActiveRequest = kktDetalizationRequestRepository.existsByTaxpayerAndKktRegIdAndStartDateAndEndDateAndStatusIn(
    taxpayer = taxpayer,
    kktRegId = request.kktRegId,
    startDate = request.startDate,
    endDate = request.endDate,
    status = KktDetalizationStatus.PROCESSING
)

if (hasActiveRequest) {
    throw ConflictRequestException("Аналогичный запрос уже находится в обработке")
}
```

**Критерии дубликата:**
- Один налогоплательщик (taxpayer)
- Одинаковый kktRegId
- Одинаковый startDate
- Одинаковый endDate
- Статус PROCESSING

---

## 🧪 Примеры тест-кейсов

### Кейс N1: Точный дубликат (все поля совпадают)

**Предусловия:**
- Существует запрос в статусе PROCESSING:
  - kktRegId: "0001234567891234"
  - startDate: "2025-01-01"
  - endDate: "2025-01-31"

**Входные данные (дубликат):**
```json
{
  "operationTaxBaseCode": null,
  "startDate": "2025-01-01",
  "endDate": "2025-01-31",
  "kktRegId": "0001234567891234"
}
```

**Ожидаемый результат:**
- HTTP 409 Conflict
- message: "Аналогичный запрос уже находится в обработке"

**Тело ответа:**
```json
{
  "code": "CONFLICT_ERROR",
  "message": "Аналогичный запрос уже находится в обработке",
  "errors": []
}
```

**Проверки БД:**
```sql
SELECT COUNT(*) FROM kkt_detalization_requests 
WHERE kkt_reg_id = '0001234567891234' 
  AND start_date = '2025-01-01' 
  AND end_date = '2025-01-31'
  AND status = 'PROCESSING';

-- Ожидаемо: 1 (только оригинальный запрос, дубликат не создан)
```

---

### Кейс N2: Дубликат с operationTaxBaseCode

**Предусловия:**
- Существует запрос в статусе PROCESSING:
  - kktRegId: "0001234567891234"
  - startDate: "2025-01-01"
  - endDate: "2025-01-31"
  - operationTaxbaseCode: "1"

**Входные данные (дубликат):**
```json
{
  "operationTaxBaseCode": "1",
  "startDate": "2025-01-01",
  "endDate": "2025-01-31",
  "kktRegId": "0001234567891234"
}
```

**Ожидаемый результат:**
- HTTP 409 Conflict
- message: "Аналогичный запрос уже находится в обработке"

**Примечание:** operationTaxBaseCode не влияет на проверку дубликатов

---

### Кейс N3: Не дубликат (разный kktRegId)

**Предусловия:**
- Существует запрос в статусе PROCESSING:
  - kktRegId: "0001234567891234"
  - startDate: "2025-01-01"
  - endDate: "2025-01-31"

**Входные данные (другая ККТ):**
```json
{
  "startDate": "2025-01-01",
  "endDate": "2025-01-31",
  "kktRegId": "0009876543219876"
}
```

**Ожидаемый результат:**
- HTTP 201 Created
- Запрос успешно создан (это не дубликат)

---

### Кейс N4: Не дубликат (разный период)

**Предусловия:**
- Существует запрос в статусе PROCESSING:
  - kktRegId: "0001234567891234"
  - startDate: "2025-01-01"
  - endDate: "2025-01-31"

**Входные данные (другой период):**
```json
{
  "startDate": "2025-01-01",
  "endDate": "2025-01-15",
  "kktRegId": "0001234567891234"
}
```

**Ожидаемый результат:**
- HTTP 201 Created
- Запрос успешно создан (это не дубликат)

---

### Кейс N5: Не дубликат (статус COMPLETED)

**Предусловия:**
- Существует запрос в статусе COMPLETED:
  - kktRegId: "0001234567891234"
  - startDate: "2025-01-01"
  - endDate: "2025-01-31"

**Входные данные:**
```json
{
  "startDate": "2025-01-01",
  "endDate": "2025-01-31",
  "kktRegId": "0001234567891234"
}
```

**Ожидаемый результат:**
- HTTP 201 Created
- Запрос успешно создан (предыдущий запрос завершён)

---

### Кейс N6: Не дубликат (статус ERROR)

**Предусловия:**
- Существует запрос в статусе ERROR:
  - kktRegId: "0001234567891234"
  - startDate: "2025-01-01"
  - endDate: "2025-01-31"

**Входные данные:**
```json
{
  "startDate": "2025-01-01",
  "endDate": "2025-01-31",
  "kktRegId": "0001234567891234"
}
```

**Ожидаемый результат:**
- HTTP 201 Created
- Запрос успешно создан (предыдущий запрос с ошибкой)

---

### Кейс N7: Дубликат (другой taxpayer)

**Предусловия:**
- Существует запрос в статусе PROCESSING для ИНН 900000000031

**Входные данные (от другого ИНН):**
```json
{
  "startDate": "2025-01-01",
  "endDate": "2025-01-31",
  "kktRegId": "0001234567891234"
}
```

**Заголовки:**
```
Authorization: Bearer test-tok...
X-INN: 9000000027
```

**Ожидаемый результат:**
- HTTP 201 Created
- Запрос успешно создан (другой налогоплательщик)

---

### Кейс N8: Дубликат с null operationTaxBaseCode

**Предусловия:**
- Существует запрос в статусе PROCESSING:
  - kktRegId: "0001234567891234"
  - startDate: "2025-01-01"
  - endDate: "2025-01-31"
  - operationTaxbaseCode: null

**Входные данные:**
```json
{
  "operationTaxBaseCode": null,
  "startDate": "2025-01-01",
  "endDate": "2025-01-31",
  "kktRegId": "0001234567891234"
}
```

**Ожидаемый результат:**
- HTTP 409 Conflict

---

### Кейс N9: Несколько PROCESSING запросов (один период, разные ККТ)

**Предусловия:**
- Существует 2 запроса в статусе PROCESSING за январь 2025:
  - ККТ 1: "0001234567891234"
  - ККТ 2: "0009876543219876"

**Входные данные (дубликат ККТ 1):**
```json
{
  "startDate": "2025-01-01",
  "endDate": "2025-01-31",
  "kktRegId": "0001234567891234"
}
```

**Ожидаемый результат:**
- HTTP 409 Conflict (дубликат для ККТ 1)

---

### Кейс N10: Попытка создать 3 одинаковых запроса подряд

**Предусловия:**
- Запросов нет

**Входные данные (3 запроса):**
```json
{
  "startDate": "2025-02-01",
  "endDate": "2025-02-28",
  "kktRegId": "0001234567891234"
}
```

**Ожидаемый результат:**
- Запрос 1: HTTP 201 Created (успешно)
- Запрос 2: HTTP 409 Conflict (дубликат)
- Запрос 3: HTTP 409 Conflict (дубликат)

**Проверки БД:**
```sql
SELECT COUNT(*) FROM kkt_detalization_requests 
WHERE kkt_reg_id = '0001234567891234' 
  AND start_date = '2025-02-01' 
  AND end_date = '2025-02-28'
  AND status = 'PROCESSING';

-- Ожидаемо: 1 (только первый запрос)
```

---

## 📊 Сводная таблица кейсов

| Кейс | Описание | Статус существующего | Ожидаемый HTTP |
|------|----------|---------------------|----------------|
| N1 | Точный дубликат | PROCESSING | 409 |
| N2 | С operationTaxBaseCode | PROCESSING | 409 |
| N3 | Разный kktRegId | PROCESSING | 201 |
| N4 | Разный период | PROCESSING | 201 |
| N5 | Статус COMPLETED | COMPLETED | 201 |
| N6 | Статус ERROR | ERROR | 201 |
| N7 | Другой taxpayer | PROCESSING | 201 |
| N8 | null operationTaxBaseCode | PROCESSING | 409 |
| N9 | Разные ККТ, один период | PROCESSING | 409 |
| N10 | 3 запроса подряд | - | 201, 409, 409 |

---

## 📝 История изменений

| Дата | Задача Jira | Изменение |
|------|-------------|-----------|
| 2026-03-26 | PKAUSN-T10 | Создан файл тест-кейса |

---

## ℹ️ Примечания

- **Важно:** Дубликат проверяется только для статуса PROCESSING
- **Критерии:** taxpayer + kktRegId + startDate + endDate + status=PROCESSING
- **operationTaxBaseCode** не влияет на проверку дубликатов
- **БД:** Дубликат не создаётся, возвращается 409 Conflict
- **Kafka:** Сообщение не отправляется при дубликате
