# N05 — Запрос на детализацию не найден (404 Not Found)

## 📋 Метаданные
- **ID тест-кейса:** TC-KKT-N05
- **Компонент:** Front-Module
- **Сервис:** KktDetalizationService
- **Таблицы БД:** kkt_detalization_requests
- **Приоритет:** 2 (Высокий)
- **Тип:** Negative / Data
- **Статус:** Активно
- **Связанные задачи Jira:** PKAUSN-T10
- **Use Case:** UC-10

---

## 📖 Описание

Проверка обработки запроса на получение карточки детализации ККТ по идентификатору, который не существует в базе данных. Система должна возвращать 404 Not Found при попытке получить несуществующий запрос.

---

## 🎯 Условия тестирования

**REST API:**
- Endpoint: `GET /api/v1/kkt-detalization/{requestId}`
- Метод авторизации: Bearer Token (JWT)

**Логика проверки:**
```kotlin
val request = kktDetalizationRequestRepository.findByRequestId(requestId)
    ?: throw NotFoundException("Запрос с id=${requestId} не найден")
```

**Предусловия:**
- Пользователь авторизован
- requestId не существует в базе данных

---

## 🧪 Примеры тест-кейсов

### Кейс N1: UUID не существует в БД

**Входные данные:**
```http
GET /api/v1/kkt-detalization/00000000-0000-0000-0000-000000000000
Authorization: Bearer test-tok...
X-INN: 900000000031
```

**Ожидаемый результат:**
- HTTP 404 Not Found
- message: "Запрос с id=00000000-0000-0000-0000-000000000000 не найден"

**Тело ответа:**
```json
{
  "code": "NOT_FOUND_ERROR",
  "message": "Запрос с id=00000000-0000-0000-0000-000000000000 не найден",
  "errors": []
}
```

---

### Кейс N2: Случайный UUID v4

**Входные данные:**
```http
GET /api/v1/kkt-detalization/550e8400-e29b-41d4-a716-446655440000
Authorization: Bearer test-tok...
X-INN: 900000000031
```

**Ожидаемый результат:**
- HTTP 404 Not Found
- message: "Запрос с id=550e8400-e29b-41d4-a716-446655440000 не найден"

---

### Кейс N3: Неверный формат UUID (слишком короткий)

**Входные данные:**
```http
GET /api/v1/kkt-detalization/550e8400-e29b
Authorization: Bearer test-tok...
X-INN: 900000000031
```

**Ожидаемый результат:**
- HTTP 400 Bad Request или 404 Not Found
- message: "Некорректный формат UUID" или "Запрос не найден"

---

### Кейс N4: Неверный формат UUID (не hex-символы)

**Входные данные:**
```http
GET /api/v1/kkt-detalization/ZZZZZZZZ-ZZZZ-ZZZZ-ZZZZ-ZZZZZZZZZZZZ
Authorization: Bearer test-tok...
X-INN: 900000000031
```

**Ожидаемый результат:**
- HTTP 400 Bad Request
- message: "Некорректный формат UUID"

---

### Кейс N5: UUID от другого налогоплательщика

**Предусловия:**
- Существует запрос с requestId = 550e8400-e29b-41d4-a716-446655440000 для ИНН 9000000027

**Входные данные:**
```http
GET /api/v1/kkt-detalization/550e8400-e29b-41d4-a716-446655440000
Authorization: Bearer <token_for_inn_900000000031>
X-INN: 900000000031
```

**Ожидаемый результат:**
- HTTP 404 Not Found или 403 Forbidden
- message: "Запрос не найден" или "Доступ запрещён"

**Примечание:** Зависит от реализации проверки прав доступа

---

### Кейс N6: UUID с неправильными дефисами

**Входные данные:**
```http
GET /api/v1/kkt-detalization/550e8400e29b41d4a716446655440000
Authorization: Bearer test-tok...
X-INN: 900000000031
```

**Ожидаемый результат:**
- HTTP 400 Bad Request
- message: "Некорректный формат UUID"

---

### Кейс N7: Пустой UUID

**Входные данные:**
```http
GET /api/v1/kkt-detalization/
Authorization: Bearer test-tok...
X-INN: 900000000031
```

**Ожидаемый результат:**
- HTTP 404 Not Found (resource not found) или 405 Method Not Allowed

---

### Кейс N8: UUID с дополнительными символами

**Входные данные:**
```http
GET /api/v1/kkt-detalization/550e8400-e29b-41d4-a716-446655440000-extra
Authorization: Bearer test-tok...
X-INN: 900000000031
```

**Ожидаемый результат:**
- HTTP 404 Not Found (resource not found)

---

### Кейс N9: Удалённый запрос

**Предусловия:**
- Запрос существовал, но был удалён из БД

**Входные данные:**
```http
GET /api/v1/kkt-detalization/550e8400-e29b-41d4-a716-446655440000
Authorization: Bearer test-tok...
X-INN: 900000000031
```

**Ожидаемый результат:**
- HTTP 404 Not Found
- message: "Запрос с id=550e8400-e29b-41d4-a716-446655440000 не найден"

---

### Кейс N10: GET после очистки БД

**Предусловия:**
- Таблица kkt_detalization_requests очищена

**Входные данные:**
```http
GET /api/v1/kkt-detalization/550e8400-e29b-41d4-a716-446655440000
Authorization: Bearer test-tok...
X-INN: 900000000031
```

**Ожидаемый результат:**
- HTTP 404 Not Found

---

## 📊 Сводная таблица кейсов

| Кейс | Описание | requestId | Ожидаемый HTTP | Код ошибки |
|------|----------|-----------|----------------|------------|
| N1 | Нулевой UUID | 00000000-... | 404 | NOT_FOUND |
| N2 | Случайный UUID | 550e8400-... | 404 | NOT_FOUND |
| N3 | Короткий UUID | 550e8400-e29b | 400/404 | VALIDATION |
| N4 | Не hex-символы | ZZZZZZZZ-... | 400 | VALIDATION |
| N5 | Чужой UUID | 550e8400-... | 404/403 | NOT_FOUND/FORBIDDEN |
| N6 | Без дефисов | 550e8400e29b... | 400 | VALIDATION |
| N7 | Пустой UUID | (empty) | 404/405 | NOT_FOUND |
| N8 | Дополнительные символы | ...-extra | 404 | NOT_FOUND |
| N9 | Удалённый запрос | 550e8400-... | 404 | NOT_FOUND |
| N10 | Очищенная БД | 550e8400-... | 404 | NOT_FOUND |

---

## 📝 История изменений

| Дата | Задача Jira | Изменение |
|------|-------------|-----------|
| 2026-03-26 | PKAUSN-T10 | Создан файл тест-кейса |

---

## ℹ️ Примечания

- **Важно:** Проверка UUID выполняется до проверки прав доступа
- **Формат UUID:** xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx (UUID v4)
- **Безопасность:** Пользователь не должен получать запросы других налогоплательщиков
- **Логирование:** Все попытки получения несуществующих запросов должны логироваться
