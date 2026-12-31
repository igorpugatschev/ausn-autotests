# P03 — Успешное получение списка запросов ККТ с фильтрацией

## 📋 Метаданные
- **ID тест-кейса:** TC-KKT-P03
- **Компонент:** Front-Module
- **Сервис:** KktDetalizationService
- **Kafka-топики:** ausn.fd-report-in, ausn.fd-report-out
- **Таблицы БД:** kkt_detalization_requests
- **Приоритет:** 2 (Высокий)
- **Тип:** Positive
- **Статус:** Активно
- **Связанные задачи Jira:** PKAUSN-T10
- **Use Case:** UC-10

---

## 📖 Описание

Проверка успешного получения списка запросов на детализацию ККТ с поддержкой фильтрации, сортировки и пагинации.

---

## 🎯 Условия тестирования

**REST API:**
- Endpoint: `GET /api/v1/kkt-detalization`
- Метод авторизации: Bearer Token (JWT)

**Предусловия:**
- У налогоплательщика есть несколько запросов на детализацию
- Запросы в разных статусах (PROCESSING, COMPLETED, ERROR)
- Пользователь авторизован

**Параметры запроса:**
| Параметр | Тип | Описание |
|----------|-----|----------|
| `page` | integer | Номер страницы (0-based) |
| `pageSize` | integer | Размер страницы (1-100) |
| `dateFrom` | date | Фильтр по дате начала (requestSentDate) |
| `dateTo` | date | Фильтр по дате конца (requestSentDate) |
| `kktRegId` | string | Фильтр по РН ККТ |
| `type` | enum | Фильтр по типу: ALL, INCOMING, OUTGOING |
| `sortBy` | enum | Сортировка: REQUEST_SENT_DATE, REQUEST_COMPLETE_DATE, KKT_REG_ID, STATUS |
| `sortOrder` | enum | Порядок: ASC, DESC |

---

## 🧪 Примеры тест-кейсов

### Кейс P1: Получение всех запросов (без фильтров)

**Входные данные:**
```
GET /api/v1/kkt-detalization?page=0&pageSize=10
```

**Заголовки:**
```
Authorization: Bearer test-tok...
X-INN: 900000000031
```

**Ожидаемый результат:**
- HTTP 200 OK
- Возвращены все запросы налогоплательщика (максимум 10)
- Сортировка по умолчанию: requestSentDate DESC

**Тело ответа:**
```json
{
  "content": [
    {
      "requestId": "550e8400-e29b-41d4-a716-446655440000",
      "name": "Детализация по ККТ за 2025-01-01 - 2025-01-31",
      "status": "COMPLETED",
      "requestSentDate": "2025-01-15T10:30:00",
      "requestCompleteDate": "2025-01-15T10:35:00",
      "documentsCount": 3,
      "kktRegId": "0001234567891234",
      "refusalToAccept": null
    },
    {
      "requestId": "660f9511-f3ac-52e5-b827-557766551111",
      "name": "Детализация по ККТ за 2025-02-01 - 2025-02-28",
      "status": "PROCESSING",
      "requestSentDate": "2025-02-10T14:20:00",
      "requestCompleteDate": null,
      "documentsCount": null,
      "kktRegId": "0009876543219876",
      "refusalToAccept": null
    }
  ],
  "currentPage": 0,
  "pageSize": 10,
  "totalPages": 1,
  "totalItems": 2
}
```

---

### Кейс P2: Фильтрация по периоду (dateFrom, dateTo)

**Входные данные:**
```
GET /api/v1/kkt-detalization?page=0&pageSize=10&dateFrom=2025-01-01&dateTo=2025-01-31
```

**Ожидаемый результат:**
- HTTP 200 OK
- Возвращены только запросы, созданные в январе 2025
- requestSentDate всех запросов в диапазоне [2025-01-01, 2025-01-31]

**Проверки:**
- Все requestSentDate >= dateFrom
- Все requestSentDate <= dateTo

---

### Кейс P3: Фильтрация по РН ККТ

**Входные данные:**
```
GET /api/v1/kkt-detalization?page=0&pageSize=10&kktRegId=0001234567891234
```

**Ожидаемый результат:**
- HTTP 200 OK
- Возвращены только запросы для указанной ККТ
- Все kktRegId = "0001234567891234"

---

### Кейс P4: Фильтрация по типу INCOMING (завершённые)

**Входные данные:**
```
GET /api/v1/kkt-detalization?page=0&pageSize=10&type=INCOMING
```

**Ожидаемый результат:**
- HTTP 200 OK
- Возвращены запросы со статусами COMPLETED и ERROR
- Статусы PROCESSING исключены

**Проверки:**
```json
// Все элементы имеют status IN [COMPLETED, ERROR]
"content": [
  {"status": "COMPLETED", ...},
  {"status": "ERROR", ...}
]
```

---

### Кейс P5: Фильтрация по типу OUTGOING (в обработке)

**Входные данные:**
```
GET /api/v1/kkt-detalization?page=0&pageSize=10&type=OUTGOING
```

**Ожидаемый результат:**
- HTTP 200 OK
- Возвращены только запросы со статусом PROCESSING

**Проверки:**
```json
// Все элементы имеют status = PROCESSING
"content": [
  {"status": "PROCESSING", ...}
]
```

---

### Кейс P6: Фильтрация по типу ALL (явно)

**Входные данные:**
```
GET /api/v1/kkt-detalization?page=0&pageSize=10&type=ALL
```

**Ожидаемый результат:**
- HTTP 200 OK
- Возвращены все запросы (аналогично отсутствию параметра type)

---

### Кейс P7: Сортировка по дате отправки (ASC)

**Входные данные:**
```
GET /api/v1/kkt-detalization?page=0&pageSize=10&sortBy=REQUEST_SENT_DATE&sortOrder=ASC
```

**Ожидаемый результат:**
- HTTP 200 OK
- Запросы отсортированы по requestSentDate по возрастанию
- Первый элемент: самый старый запрос

**Проверки:**
```javascript
// requestSentDate отсортированы по возрастанию
content[i].requestSentDate <= content[i+1].requestSentDate
```

---

### Кейс P8: Сортировка по дате завершения (DESC)

**Входные данные:**
```
GET /api/v1/kkt-detalization?page=0&pageSize=10&sortBy=REQUEST_COMPLETE_DATE&sortOrder=DESC
```

**Ожидаемый результат:**
- HTTP 200 OK
- Запросы отсортированы по requestCompleteDate по убыванию
- Запросы с null requestCompleteDate в конце

---

### Кейс P9: Пагинация (страница 1 из 2)

**Предусловия:**
- У налогоплательщика 15 запросов

**Входные данные:**
```
GET /api/v1/kkt-detalization?page=0&pageSize=10
```

**Ожидаемый результат:**
- HTTP 200 OK
- currentPage = 0
- pageSize = 10
- totalItems = 15
- totalPages = 2
- content.length = 10

---

### Кейс P10: Пагинация (страница 2 из 2)

**Предусловия:**
- У налогоплательщика 15 запросов

**Входные данные:**
```
GET /api/v1/kkt-detalization?page=1&pageSize=10
```

**Ожидаемый результат:**
- HTTP 200 OK
- currentPage = 1
- pageSize = 10
- totalItems = 15
- totalPages = 2
- content.length = 5

---

### Кейс P11: Комбинированная фильтрация (период + ККТ)

**Входные данные:**
```
GET /api/v1/kkt-detalization?page=0&pageSize=10&dateFrom=2025-01-01&dateTo=2025-03-31&kktRegId=0001234567891234
```

**Ожидаемый результат:**
- HTTP 200 OK
- Возвращены запросы для ККТ 0001234567891234
- requestSentDate в диапазоне [2025-01-01, 2025-03-31]

---

### Кейс P12: Пустой результат (нет запросов)

**Предусловия:**
- У налогоплательщика нет запросов на детализацию

**Входные данные:**
```
GET /api/v1/kkt-detalization?page=0&pageSize=10
```

**Ожидаемый результат:**
- HTTP 200 OK
- content: []
- totalItems: 0
- totalPages: 0

**Тело ответа:**
```json
{
  "content": [],
  "currentPage": 0,
  "pageSize": 10,
  "totalPages": 0,
  "totalItems": 0
}
```

---

### Кейс P13: Фильтрация по одному дню

**Входные данные:**
```
GET /api/v1/kkt-detalization?page=0&pageSize=10&dateFrom=2025-01-15&dateTo=2025-01-15
```

**Ожидаемый результат:**
- HTTP 200 OK
- Возвращены запросы, созданные 15.01.2025
- requestSentDate всех запросов = 2025-01-15

---

### Кейс P14: Максимальный размер страницы (pageSize=100)

**Входные данные:**
```
GET /api/v1/kkt-detalization?page=0&pageSize=100
```

**Ожидаемый результат:**
- HTTP 200 OK
- pageSize = 100
- Возвращено максимум 100 запросов на странице

---

### Кейс P15: Сортировка по ККТ

**Входные данные:**
```
GET /api/v1/kkt-detalization?page=0&pageSize=10&sortBy=KKT_REG_ID&sortOrder=ASC
```

**Ожидаемый результат:**
- HTTP 200 OK
- Запросы отсортированы по kktRegId по возрастанию (лексикографически)

---

## 📊 Сводная таблица кейсов

| Кейс | Описание | Фильтры | Сортировка | Ожидаемый HTTP |
|------|----------|---------|------------|----------------|
| P1 | Все запросы | Нет | DESC (default) | 200 |
| P2 | По периоду | dateFrom, dateTo | DESC | 200 |
| P3 | По ККТ | kktRegId | DESC | 200 |
| P4 | Тип INCOMING | type=INCOMING | DESC | 200 |
| P5 | Тип OUTGOING | type=OUTGOING | DESC | 200 |
| P6 | Тип ALL | type=ALL | DESC | 200 |
| P7 | Сортировка ASC | Нет | ASC | 200 |
| P8 | Сортировка по дате завершения | Нет | DESC | 200 |
| P9 | Пагинация (стр 1) | Нет | DESC | 200 |
| P10 | Пагинация (стр 2) | Нет | DESC | 200 |
| P11 | Комбо (период + ККТ) | dateFrom, dateTo, kktRegId | DESC | 200 |
| P12 | Пустой результат | Нет | DESC | 200 |
| P13 | Один день | dateFrom=dateTo | DESC | 200 |
| P14 | pageSize=100 | Нет | DESC | 200 |
| P15 | Сортировка по ККТ | Нет | ASC | 200 |

---

## 📝 История изменений

| Дата | Задача Jira | Изменение |
|------|-------------|-----------|
| 2026-03-26 | PKAUSN-T10 | Создан файл тест-кейса |

---

## ℹ️ Примечания

- **Пагинация:** 0-based (первая страница page=0)
- **pageSize:** 1-100
- **type:** 
  - ALL/null = все статусы
  - INCOMING = COMPLETED + ERROR
  - OUTGOING = PROCESSING
- **sortBy:** REQUEST_SENT_DATE (default), REQUEST_COMPLETE_DATE, KKT_REG_ID, STATUS
- **sortOrder:** DESC (default), ASC
