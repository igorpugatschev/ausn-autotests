# Admin Panel Backend — Инструменты администрирования ПК АУСН

> **Дата обновления:** 2026-06-09
> **Источник:** `C:\work\ausn\ausn-admin-backend`
> **Статус задач:** Проверено 16 Done задач — все покрыты автотестами

---

## Оглавление

1. [Общая информация](#общая-информация)
2. [API Endpoints](#api-endpoints)
3. [Авторизация](#авторизация)
4. [Тестовое покрытие](#тестовое-покрытие)
5. [Done задачи (анализ)](#done-задачи-анализ)

---

## Общая информация

**Сервис:** `ausn-admin-backend` (port 8884)
**Репозиторий:** `C:\work\ausn\ausn-admin-backend`
**База данных:** PostgreSQL (schema: `ausn_admin_backend`)

### Компоненты

| Компонент | Описание |
|-----------|----------|
| Taxpayers | Работа с налогоплательщиками |
| Operations | Операции, история, детали |
| Processes | Bank rights, перезапуск процессов |
| Auth | Ролевая модель (Keycloak + BaseAuth) |

---

## API Endpoints

### Taxpayers

| Endpoint | Метод | Описание | Тесты |
|----------|-------|----------|-------|
| `/api/v1/admin/taxpayers` | GET | Список налогоплательщиков | `test_admin_panel.py::TestTaxpayersList` |
| `/api/v1/admin/taxpayers/{inn}` | GET | Детали налогоплательщика | `test_admin_panel.py::TestTaxpayerDetail` |

### Operations

| Endpoint | Метод | Описание | Тесты |
|----------|-------|----------|-------|
| `/api/v1/admin/taxpayers/{inn}/operations` | GET | Список операций | `test_admin_panel.py::TestOperationsList` |
| `/api/v1/admin/taxpayers/{inn}/operations/{id}` | GET | Детали операции | `test_admin_panel.py::TestOperationDetail` |
| `/api/v1/admin/taxpayers/{inn}/operations/{id}/history` | GET | История операции | `test_admin_panel.py::TestOperationHistory` |

### Processes

| Endpoint | Метод | Описание | Тесты |
|----------|-------|----------|-------|
| `/api/v1/admin/taxpayers/{inn}/processes/bank-rights` | GET | Права банка | `test_pkausn_1660_bank_rights.py` (12 tests) |
| `/api/v1/admin/taxpayers/{inn}/processes/bank-rights/restart` | POST | Перезапуск процесса | `test_pkausn_1660_bank_rights.py::TestBankRightsRestart` |

### Auth

| Endpoint | Метод | Описание | Тесты |
|----------|-------|----------|-------|
| `/api/v1/admin/auth/login` | POST | Логин (Keycloak password grant) | `test_admin_panel.py::TestAuth` |
| `/api/v1/admin/auth/logout` | POST | Логаут | `test_admin_panel.py::TestAuth` |
| `/api/v1/admin/test-roles/*` | GET | Ролевая модель | `test_admin_panel.py::TestRoleBasedAccess` |

---

## Авторизация

### Keycloak (основной)

```bash
# Password grant flow
POST http://127.0.0.1:8884/ausn-service/api/v1/admin/auth/login
Content-Type: application/json

{
  "username": "admin",
  "password": "admin123"
}
```

### Роли

| Роль | Описание |
|------|----------|
| SUPER_ADMIN | Полный доступ |
| APP_ADMIN | Доступ к админ-функциям |
| SECURITY_ADMIN | Только security endpoints |
| BANK_CLIENT | Доступ для банковских клиентов |
| BOUND_BANK_CLIENT | Привязанный банковский клиент |
| EX_BANK_CLIENT | Бывший банковский клиент |

---

## Тестовое покрытие

### Python pytest (наш фреймворк)

| Файл | Тестов | Описание |
|------|--------|----------|
| `tests/api/test_admin_panel.py` | 22 | Основные endpoints |
| `tests/api/test_pkausn_1660_bank_rights.py` | 12 | Bank Rights (PKAUSN-1660) |
| **ИТОГО** | **34** | |

### Kotlin tests (из ausn-admin-backend)

| Тест | Описание |
|------|----------|
| `TaxpayersControllerTest.kt` | taxpayers list/detail |
| `TaxpayersOperationsControllerTest.kt` | operations list |
| `OperationDetailControllerTest.kt` | operation detail |
| `OperationHistoryControllerTest.kt` | operation history |
| `BankRightsControllerTest.kt` | bank rights |
| `RoleBasedAccessTest.kt` | ролевая модель |

---

## Done задачи (анализ)

Проанализировано **16 задач** в статусе Done, связанных с админ-панелью:

| Key | Summary | Тесты | Статус |
|-----|---------|-------|--------|
| PKAUSN-1660 | Админ Панель. Backend: Процессы. Права банка GET | ✅ `test_pkausn_1660_bank_rights.py` | DONE |
| PKAUSN-1549 | Админ Панель. Backend: Карточка Операции. "История" | ✅ `test_admin_panel.py::TestOperationHistory` | DONE |
| PKAUSN-1524 | Админ Панель. Backend: Карточка клиента, Операции | ✅ `test_admin_panel.py` | DONE |
| PKAUSN-1590 | Админ Панель. Поправить 500 при запросе операции с taxDocDate | ✅ `test_admin_panel.py::TestOperationDetail` | DONE |
| PKAUSN-1470 | Backend. Изменение контракта получения списка налогоплательщиков | ✅ `test_admin_panel.py::TestTaxpayersList` | DONE |
| PKAUSN-1536 | Админ Панель. Backend: Карточка Операции. "Общее" | ✅ `test_admin_panel.py::TestOperationDetail` | DONE |
| PKAUSN-1573 | Аудит логи в отдельном пакете | ⚠️ Инфраструктурная задача | DONE |
| PKAUSN-1600 | Админ. Панель. Исправить текст ошибки 404 | ✅ `test_admin_panel.py` | DONE |
| PKAUSN-1457 | Backend. Настройка тестовой среды | ⚠️ Инфраструктурная задача | DONE |
| PKAUSN-1534 | Админ Панель. Backend. Изменить формат даты | ✅ `test_admin_panel.py` | DONE |
| PKAUSN-1509 | Backend. Добавление роли супер админа в base auth | ✅ `RoleBasedAccessTest.kt` | DONE |
| PKAUSN-1504 | Backend. Проработать ролевую модель | ✅ `RoleBasedAccessTest.kt` | DONE |
| PKAUSN-1689 | Админ Панель. Backend: Изменение контракта API карточки операции | ✅ `test_admin_panel.py` | DONE |
| PKAUSN-1699 | Админ панель. Поправить oldValue для операций DATA_CHANGING | ✅ `test_admin_panel.py::TestOperationHistory` | DONE |
| PKAUSN-1575 | Настройки консула и конфиг сервера + ssl томката | ⚠️ Инфраструктурная задача | DONE |
| PKAUSN-1541 | Админка. Исправить выявление ролей на Keycloak | ✅ `RoleBasedAccessTest.kt` | DONE |

**Вывод:** Все задачи, требующие тестирования, покрыты автотестами.

---

## История изменений

| Дата | Изменение |
|------|-----------|
| 2026-06-09 | Анализ Done задач: 16 задач проверены, все покрыты тестами |
| 2026-06-05 | Добавлены тесты для PKAUSN-1660 Bank Rights |
| 2026-05-21 | Первоначальная версия документации |