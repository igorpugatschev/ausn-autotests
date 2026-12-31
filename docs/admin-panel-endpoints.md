# Админ. панель ПК АУСН — Доступные эндпоинты

**Источник:** Confluence pageId=181503705

**Статус:** Функционал в разработке

**Base URL:** `http://127.0.0.1:8884/ausn-service`

**Auth:** Keycloak password grant

---

## Доступные эндпоинты (12)

### Auth (5)

| Method | Endpoint | Описание |
|--------|----------|----------|
| GET | `/api/v1/admin/auth/config` | Конфигурация auth |
| POST | `/api/v1/admin/auth/login` | Логин по credentials |
| POST | `/api/v1/admin/auth/by-code` | Auth по Keycloak code |
| POST | `/api/v1/admin/auth/refresh-token` | Refresh токена |
| POST | `/api/v1/admin/auth/logout` | Logout |

### Taxpayers (6)

| Method | Endpoint | Описание |
|--------|----------|----------|
| GET | `/api/v1/admin/taxpayers` | Список налогоплательщиков (пагинация) |
| GET | `/api/v1/admin/taxpayers/{inn}` | Детали налогоплательщика |
| GET | `/api/v1/admin/taxpayers/{inn}/operations` | Операции (пагинация, фильтры) |
| GET | `/api/v1/admin/taxpayers/{inn}/operations/{id}` | Детали операции |
| GET | `/api/v1/admin/taxpayers/{inn}/operations/{id}/history` | История операции |
| GET | `/api/v1/admin/taxpayers/{inn}/processes/bank-rights` | Права банка (Bank Rights API) |

### Test (1)

| Method | Endpoint | Описание |
|--------|----------|----------|
| GET | `/api/v1/admin/test` | Тестовый endpoint |

---

## Тесты уже покрыты (PKAUSN-1660)

- ✅ `GET /api/v1/admin/taxpayers/{inn}/processes/bank-rights` (7 тестов)
- ✅ `POST /api/v1/admin/taxpayers/{inn}/processes/bank-rights/restart` (1 тест, skip)

---

## Требуют тестирования

### 1. Taxpayers List
```
GET /api/v1/admin/taxpayers?page=0&pageSize=20
Response: {
  "content": [{"inn": "...", "ausnStatus": "..."}],
  "currentPage": 0,
  "pageSize": 20,
  "totalPages": N
}
```

### 2. Taxpayer Detail
```
GET /api/v1/admin/taxpayers/{inn}
Response: {
  "inn": "...",
  "ausnStatus": "IS_IN_AUSN|WAS_IN_AUSN|WILL_BE_IN_AUSN",
  "bindPartnerStatus": "BIND|...",
  "name": "...",
  "taxObject": "INCOME|EXPENSE",
  "oktmo": "...",
  "registrationTime": "...",
  "permissions": ["DEFAULT|AGGREGATES|TAXES"],
  ...
}
```

### 3. Operations List
```
GET /api/v1/admin/taxpayers/{inn}/operations?page=0&pageSize=20&status=FAILED
Response: {
  "content": [{
    "id": "...",
    "status": "INIT|PROCESSING|FAILED|FINISHED",
    "amount": "...",
    "categorySource": "AUTO|MANUAL",
    ...
  }],
  "currentPage": 0,
  "pageSize": 20,
  "totalPages": N
}
```

### 4. Operation Detail
```
GET /api/v1/admin/taxpayers/{inn}/operations/{id}
Response: {
  "inn": "...",
  "id": "...",
  "status": "...",
  "amount": "...",
  "markUpItems": [...],
  "payer": {},
  "recipient": {}
}
```

### 5. Operation History
```
GET /api/v1/admin/taxpayers/{inn}/operations/{id}/history
Response: {
  "inn": "...",
  "id": "...",
  "events": [{
    "changerSide": "BANK|SYSTEM",
    "eventType": "...",
    "oldValue": "...",
    "newValue": "...",
    "changedAt": "..."
  }]
}
```

### 6. Auth Config
```
GET /api/v1/admin/auth/config
Response: {
  "authFormUrl": "http://..."
}
```

### 7. Auth Login
```
POST /api/v1/admin/auth/login
Body: {"login": "...", "password": "..."}
Response: {"accessToken": "..."}
```

### 8. Auth Logout
```
POST /api/v1/admin/auth/logout
Body: {"refreshToken": "..."}
```

---

## План тестирования

| # | Endpoint | Tests |
|---|----------|-------|
| 1 | GET /taxpayers | list, pagination, filters |
| 2 | GET /taxpayers/{inn} | detail, unknown inn (404) |
| 3 | GET /taxpayers/{inn}/operations | list, filters (status, date) |
| 4 | GET /taxpayers/{inn}/operations/{id} | detail, unknown (404) |
| 5 | GET /taxpayers/{inn}/operations/{id}/history | history events |
| 6 | GET /admin/auth/config | auth form URL |
| 7 | POST /admin/auth/login | success, invalid credentials |
| 8 | POST /admin/auth/logout | logout |
| 9 | GET /admin/test | health check |

**Всего: ~20-25 тестов**