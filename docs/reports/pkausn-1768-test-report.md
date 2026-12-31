# QA-TASK-FLOW: PKAUSN-1768 — Отчёт

**Дата:** 2026-06-15  
**Задача:** Админ Панель. Backend. Поправить логику значения `isSentRestartPossible`  
**Статус Jira:** In Test  
**Источник контракта:** Confluence pageId=191365480  

## Проверяемое Поведение

`GET /api/v1/admin/operations/{operationId}/processes` должен возвращать:

- `isSentRestartPossible = true`, если `operations.status = AWAITING_REGISTRATION` и нет записи в `operations_cancel`;
- `isSentRestartPossible = false`, если `operations.status = FAILED` и есть запись в `operations_cancel`.

## Источники

- Jira PKAUSN-1768: описание бага и ожидаемые значения.
- Confluence pageId=191365480: правила `possibilities`.
- `ausn-admin-backend`: тесты `OperationProcessesControllerTest`.
- `ausn-core`: endpoint `/api/v1/operations/{operationId}/processes`.

## Тесты

Файл: `tests/api/test_admin_operation_processes.py`

| ID | Название | Результат | Примечание |
|----|----------|-----------|------------|
| TC-1768-01 | AWAITING_REGISTRATION без отмены разрешает перезапуск отправки | SKIPPED | На стенде нет подходящей операции |
| TC-1768-02 | FAILED с записью отмены запрещает перезапуск отправки | SKIPPED | admin-backend не доступается до core |

## Запуск

```bash
.venv\Scripts\python.exe -m pytest tests\api\test_admin_operation_processes.py::TestOperationProcessesRegression -q
```

Итог прогона регрессионного класса: `0 failed`, часть сценариев `skipped` из-за данных/инфраструктуры стенда.

## Найденные Ограничения

Для операции `FAILED` с `operations_cancel` admin-backend вернул `500`:

```json
{
  "error": "INTERNAL_SERVER_ERROR",
  "message": "I/O error on GET request for \"http://core:8080/api/v1/operations/.../processes\": null"
}
```

Нужна проверка доступности Core из окружения admin-backend перед финальным функциональным подтверждением бага.
