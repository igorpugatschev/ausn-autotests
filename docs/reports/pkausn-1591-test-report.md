# QA-TASK-FLOW: PKAUSN-1591 — Отчёт

**Дата:** 2026-06-15  
**Задача:** Админ Панель. Backend: Карточка операции. Процессы. GET  
**Статус Jira:** In Test  
**Источник контракта:** Confluence pageId=191365480  

## API Endpoint(s)

- `GET /api/v1/admin/operations/{operationId}/processes`
- `POST /api/v1/admin/operations/{operationId}/processes/sent-restart`
- `POST /api/v1/admin/operations/{operationId}/processes/cancel`
- `POST /api/v1/admin/operations/{operationId}/processes/cancel-restart`

## Анализ

Jira содержит противоречие: описание упоминает `POST /processes`, но заголовок и контракт Confluence задают `GET /api/v1/admin/operations/{operationId}/processes`. Связанные задачи: PKAUSN-1767 и PKAUSN-1768.

Коммиты найдены в `ausn-admin-backend` и `ausn-core`:

- `0b40116`, `665db8a` — `ausn-admin-backend`
- `344b937c`, `d5655f26` — `ausn-core`

## Реализация Тестов

- Добавлена Pydantic-модель `OperationProcessesResponse`.
- Расширен `tests/api/test_admin_operation_processes.py`.
- Зарегистрированы маркеры `pkausn_1591`, `pkausn_1705`, `pkausn_1767`, `pkausn_1768`.

## Результат

Команды:

```bash
.venv\Scripts\python.exe -m ruff check tests\api\test_admin_operation_processes.py src\models\api\operation.py
.venv\Scripts\python.exe -m pytest tests\api\test_admin_operation_processes.py --collect-only -q
```

Итог:

- `ruff`: passed
- `pytest --collect-only`: 21 tests collected

## Риски

При вызове GET для динамически найденных операций admin-backend возвращает `500` с причиной `I/O error on GET request for "http://core:8080/..."`. Это классифицировано как недоступность Core из admin-backend на стенде, не как проверенное расхождение бизнес-логики.
