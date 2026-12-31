# QA-TASK-FLOW: PKAUSN-1767 — Отчёт

**Дата:** 2026-06-15  
**Задача:** Админ Панель. Backend. Исправить статусы `sentProcess` / `cancelProcess`  
**Статус Jira:** In Test  
**Источник контракта:** Confluence pageId=191365480  

## Проверяемое Поведение

`GET /api/v1/admin/operations/{operationId}/processes` должен маппить:

- `operations.current_status = CANCELED` в `sentProcess.status = SUCCESS`;
- `operations_cancel.current_status = NOT_FOUND` в `cancelProcess.status = PROCESSING`.

## Источники

- Jira PKAUSN-1767: описание факта/ожидания.
- Confluence pageId=191365480: справочник `process_status`.
- Коммиты:
  - `c143156`, `4264f8f` в `ausn-admin-backend`;
  - `7a53a4cb`, `d5f854f3` в `ausn-core`.

## Тесты

Файл: `tests/api/test_admin_operation_processes.py`

| ID | Название | Результат | Примечание |
|----|----------|-----------|------------|
| TC-1767-01 | CANCELED операция маппится в `sentProcess.status = SUCCESS` | SKIPPED | admin-backend не доступается до core |
| TC-1767-02 | `operations_cancel.status = NOT_FOUND` маппится в `PROCESSING` | SKIPPED | На стенде нет подходящей записи |

## Запуск

```bash
.venv\Scripts\python.exe -m pytest tests\api\test_admin_operation_processes.py::TestOperationProcessesRegression -q
```

## Риск

На текущем стенде нельзя подтвердить исправление end-to-end из-за `500` на вызове admin-backend к `http://core:8080`. Тесты готовы к автоматической проверке после восстановления связи сервисов и появления тестовых данных.
