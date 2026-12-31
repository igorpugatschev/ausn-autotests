# QA-TASK-FLOW: PKAUSN-1593 — Отчёт

**Дата:** 2026-06-19
**Задача:** PKAUSN-1593 — Админ Панель. Backend: Карточка операции. Процессы. POST Отмена
**Статус Jira:** In Test

## Источники

- Jira: PKAUSN-1593
- Confluence: `[Карточка Оп - Процессы] 6.3 API-контракт`, pageId `191365480`
- Исходники: `ausn-admin-backend` `OperationCancelControllerTest`, `ausn-core` `OperationCancelProcessControllerTest`, `OperationProcessRules`

## Контракт

- `POST /api/v1/admin/operations/{operationId}/processes/cancel`
- Успех: `200 OK`, создаётся `operations_cancel` со статусом `CREATED`.
- Запрещённое действие: `409 ACTION_NOT_ALLOWED`.
- Без авторизации или с невалидным токеном: `401`.

## Тест-кейсы

| ID | Название | Результат | Примечание |
|----|----------|-----------|------------|
| TC-1593-01 | Успешная отмена операции `FINISHED` | PASSED | Проверена запись `operations_cancel.CREATED` |
| TC-1593-02 | Отмена операции `INIT` запрещена | PASSED | Проверен `409`, запись отмены не создана |
| TC-1593-03 | Запрос без авторизации | PASSED | `401` |
| TC-1593-04 | Невалидный токен | PASSED | `401` |

## Запуск

```bash
$env:PYTHONUTF8='1'; .venv\Scripts\python.exe -m pytest -m pkausn_1593 -q -s
```

**Итог:** `4 passed, 1522 deselected in 21.28s`.

## Файлы

- `tests/api/test_admin_operation_processes.py`
- `pytest.ini`
