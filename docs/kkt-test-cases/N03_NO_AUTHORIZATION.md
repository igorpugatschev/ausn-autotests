# N03 — Отсутствие авторизации (401 Unauthorized)

## 📋 Метаданные
- **ID тест-кейса:** TC-KKT-N03
- **Компонент:** Front-Module
- **Сервис:** KktDetalizationController
- **Таблицы БД:** kkt_detalization_requests
- **Приоритет:** 1 (Критичный)
- **Тип:** Negative / Security
- **Статус:** Активно
- **Связанные задачи Jira:** PKAUSN-T10
- **Use Case:** UC-10

---

## 📖 Описание

Проверка обработки запросов без авторизации или с недействительным токеном. Система должна отклонять все запросы к API детализации ККТ без действительного JWT-токена.

---

## 🎯 Условия тестирования

**REST API:**
- Endpoints:
  - `POST /api/v1/kkt-detalization`
  - `GET /api/v1/kkt-detalization/{requestId}`
  - `GET /api/v1/kkt-detalization`
- Security: `@Secured("AUSN_FULL", "EX_BANK_CLIENT")`

**Требования к авторизации:**
- Заголовок: `Authorization: Bearer <JWT_TOKEN>`
- Токен должен быть действителен (не истёк, подписан доверенным ключом)
- Токен должен содержать ИНН пользователя

---

## 🧪 Примеры тест-кейсов

### Кейс N1: POST без заголовка Authorization

**Входные данные:**
```http
POST /api/v1/kkt-detalization
Content-Type: application/json

{
  "startDate": "2025-01-01",
  "endDate": "2025-01-31",
  "kktRegId": "0001234567891234"
}
```

**Ожидаемый результат:**
- HTTP 401 Unauthorized
- message: "Отсутствует заголовок авторизации" или "Unauthorized"

**Тело ответа:**
```json
{
  "code": "AUTH_ERROR",
  "message": "Отсутствует заголовок авторизации"
}
```

**Проверки БД:**
```sql
SELECT COUNT(*) FROM kkt_detalization_requests 
WHERE start_date = '2025-01-01' AND end_date = '2025-01-31';

-- Ожидаемо: 0 (запись не создана)
```

---

### Кейс N2: GET без заголовка Authorization

**Входные данные:**
```http
GET /api/v1/kkt-detalization/550e8400-e29b-41d4-a716-446655440000
```

**Ожидаемый результат:**
- HTTP 401 Unauthorized

---

### Кейс N3: POST с пустым токеном

**Входные данные:**
```http
POST /api/v1/kkt-detalization
Authorization: Bearer 
test-token: application/json

{
  "startDate": "2025-01-01",
  "endDate": "2025-01-31",
  "kktRegId": "0001234567891234"
}
```

**Ожидаемый результат:**
- HTTP 401 Unauthorized

---

### Кейс N4: POST с недействительным токеном

**Входные данные:**
```http
POST /api/v1/kkt-detalization
Authorization: Bearer invalid_token_12345
Content-Type: application/json

{
  "startDate": "2025-01-01",
  "endDate": "2025-01-31",
  "kktRegId": "0001234567891234"
}
```

**Ожидаемый результат:**
- HTTP 401 Unauthorized
- message: "Недействительный токен" или "Invalid token"

---

### Кейс N5: POST с просроченным токеном

**Предусловия:**
- Токен был выдан более 24 часов назад (истёк срок действия)

**Входные данные:**
```http
POST /api/v1/kkt-detalization
Authorization: Bearer <expired_jwt_token>
Content-Type: application/json

{
  "startDate": "2025-01-01",
  "endDate": "2025-01-31",
  "kktRegId": "0001234567891234"
}
```

**Ожидаемый результат:**
- HTTP 401 Unauthorized
- message: "Срок действия токена истёк" или "Token expired"

---

### Кейс N6: GET с токеном без ИНН

**Предусловия:**
- Токен действителен, но не содержит claim "INN" или "sub"

**Входные данные:**
```http
GET /api/v1/kkt-detalization/550e8400-e29b-41d4-a716-446655440000
Authorization: Bearer <token_without_inn>
```

**Ожидаемый результат:**
- HTTP 400 Bad Request или 401 Unauthorized
- message: "Не удалось извлечь ИНН из JWT" или "Token does not contain INN claim"

---

### Кейс N7: POST с токеном другого пользователя

**Предусловия:**
- Токен действителен, но принадлежит другому налогоплательщику (ИНН 9000000027)

**Входные данные:**
```http
POST /api/v1/kkt-detalization
Authorization: Bearer <token_for_inn_9000000027>
Content-Type: application/json

{
  "startDate": "2025-01-01",
  "endDate": "2025-01-31",
  "kktRegId": "0001234567891234"
}
```

**Ожидаемый результат:**
- HTTP 201 Created (запрос создан для ИНН из токена)
- **Примечание:** Запрос будет создан для налогоплательщика, указанного в токене

---

### Кейс N8: GET списка без авторизации

**Входные данные:**
```http
GET /api/v1/kkt-detalization?page=0&pageSize=10
```

**Ожидаемый результат:**
- HTTP 401 Unauthorized

---

### Кейс N9: POST с неправильным форматом Authorization

**Входные данные:**
```http
POST /api/v1/kkt-detalization
Authorization: Basic dXNlcjpwYXNzd29yZA==
Content-Type: application/json

{
  "startDate": "2025-01-01",
  "endDate": "2025-01-31",
  "kktRegId": "0001234567891234"
}
```

**Ожидаемый результат:**
- HTTP 401 Unauthorized
- message: "Неподдерживаемый метод авторизации" или "Invalid authorization scheme"

---

### Кейс N10: POST с токеном без префикса "Bearer"

**Входные данные:**
```http
POST /api/v1/kkt-detalization
Authorization: test-token-00090000000000000000000000000000000000000000000000000
Content-Type: application/json

{
  "startDate": "2025-01-01",
  "endDate": "2025-01-31",
  "kktRegId": "0001234567891234"
}
```

**Ожидаемый результат:**
- HTTP 401 Unauthorized

---

## 📊 Сводная таблица кейсов

| Кейс | Описание | Ожидаемый HTTP | Код ошибки |
|------|----------|----------------|------------|
| N1 | Без заголовка Authorization | 401 | AUTH_ERROR |
| N2 | GET без авторизации | 401 | AUTH_ERROR |
| N3 | Пустой токен | 401 | AUTH_ERROR |
| N4 | Недействительный токен | 401 | AUTH_ERROR |
| N5 | Просроченный токен | 401 | TOKEN_EXPIRED |
| N6 | Токен без ИНН | 400/401 | MISSING_INN |
| N7 | Токен другого пользователя | 201 | - |
| N8 | GET списка без авторизации | 401 | AUTH_ERROR |
| N9 | Неправильный формат (Basic) | 401 | AUTH_ERROR |
| N10 | Без префикса "Bearer" | 401 | AUTH_ERROR |

---

## 📝 История изменений

| Дата | Задача Jira | Изменение |
|------|-------------|-----------|
| 2026-03-26 | PKAUSN-T10 | Создан файл тест-кейса |

---

## ℹ️ Примечания

- **Security:** `@Secured("AUSN_FULL", "EX_BANK_CLIENT")` требует роли AUSN_FULL или EX_BANK_CLIENT
- **JWT:** Токен должен содержать ИНН пользователя (в claim "sub" или "INN")
- **БД:** Запросы не создаются при ошибке авторизации
- **Kafka:** Сообщения не отправляются при ошибке авторизации
- **Логирование:** Все попытки без авторизации должны логироваться
