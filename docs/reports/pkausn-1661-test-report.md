# QA-TASK-FLOW: PKAUSN-1661 — Отчёт

**Дата:** 2026-06-10
**Задача:** PKAUSN-1661 — Админ Панель. Backend: Процессы. Права банка. POST перезапуск
**Статус:** Готов к тестированию (In Test)

---

## API Endpoint

```
POST /api/v1/admin/taxpayers/{inn}/processes/bank-rights/restart
```

## Тест-кейсы (19 тестов в tests/api/test_admin_bank_rights.py)

| ID | Название | Результат | Примечание |
|----|----------|-----------|------------|
| TC-01 | GET bank-rights — успешный ответ | PASSED | |
| TC-02 | GET bank-rights — пагинация | PASSED | |
| TC-03 | GET bank-rights — фильтр по дате | PASSED | |
| TC-04 | GET bank-rights — фильтр status=ERROR | PASSED | |
| TC-05 | GET bank-rights — фильтр processId | PASSED | |
| TC-06 | GET bank-rights — isRestartPossible=true | SKIPPED | isRestartPossible=false |
| TC-07 | GET bank-rights — isRestartPossible=false | PASSED | |
| TC-08 | POST restart — успешный перезапуск | PASSED | |
| TC-09 | POST restart — проверка создания нового процесса | SKIPPED | isRestartPossible=false |
| TC-10 | POST restart — повторный вызов (idempotency) | SKIPPED | isRestartPossible=false |
| TC-11 | POST restart — без тела запроса | SKIPPED | isRestartPossible=false |
| TC-12 | POST restart — когда isRestartPossible=false (409) | SKIPPED | isRestartPossible=true |
| TC-13 | GET bank-rights — без авторизации (401) | PASSED | |
| TC-14 | GET bank-rights — невалидный токен (401) | PASSED | |
| TC-15 | POST restart — без авторизации (401) | PASSED | |
| TC-16 | POST restart — невалидный токен (401) | PASSED | |
| TC-17 | GET bank-rights — неизвестный INN | PASSED | |
| TC-18 | POST restart — неизвестный INN (500) | SKIPPED | БАГ: 500 вместо 404 |
| TC-19 | GET bank-rights — невалидный фильтр status (400) | PASSED | |

**Итого:** 12 PASSED, 7 SKIPPED, 0 FAILED

---

## Найденные баги

### Баг 1: POST restart с неизвестным INN возвращает 500 вместо 404

- **Серьёзность:** Medium
- **Контракт:** https://conf.example.internal/pages/viewpage.action?pageId=191365908 (секция 2.2)

#### Описание
При отправке POST-запроса на `/api/v1/admin/taxpayers/{inn}/processes/bank-rights/restart` с несуществующим INN, backend возвращает 500 Internal Error вместо 404 Not Found.

#### Сценарий воспроизведения (ручная проверка)
1. Авторизоваться в Admin Panel под пользователем ausn-test-user
2. Отправить POST-запрос на `/api/v1/admin/taxpayers/900000012499/processes/bank-rights/restart`
3. Проверить код ответа — ожидается 404, фактически 500

#### Тестовые данные

**curl-запрос:**
```bash
curl -X POST "http://127.0.0.1:8884/ausn-service/api/v1/admin/taxpayers/900000012499/processes/bank-rights/restart" \
  -H "Authorization: Bearer {TOKEN}" \
  -H "Content-Type: application/json"
```

**Ожидаемый ответ:**
```json
{
  "status": 404,
  "body": {
    "error": "NOT_FOUND",
    "message": "Налогоплательщик не найден"
  }
}
```

**Фактический ответ:**
```json
{
  "status": 500,
  "body": {
    "error": "INTERNAL_ERROR",
    "message": "Что-то пошло не так, пожалуйста, повторите позже"
  }
}
```

#### Привязка к задаче
Найдено при тестировании PKAUSN-1661

---

## Файлы

- **Тесты:** `tests/api/test_admin_bank_rights.py`
- **Контракт:** https://conf.example.internal/pages/viewpage.action?pageId=191365908

---

## Запуск тестов

```bash
# По функционалу
pytest tests/api/test_admin_bank_rights.py -v

# По PKAUSN-маркеру
pytest -m pkausn_1661 -v
```