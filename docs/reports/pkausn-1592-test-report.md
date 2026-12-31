# QA-TASK-FLOW: PKAUSN-1592 — отчёт

**Дата:** 2026-06-19  
**Задача:** PKAUSN-1592 — Админ Панель. Backend: Карточка операции. Процессы. POST Перезапуск отправки  
**Статус Jira:** In Test  
**Итог QA:** тестирование завершено успешно на восстановленном тестовом стенде.

## Контракт

Источник: Confluence page `191365480`, раздел `2. Перезапуск отправки операции`.

- `POST /api/v1/admin/operations/{operationId}/processes/sent-restart`
- Успех: `200 OK`, операция переводится в `INIT`.
- Запрет действия: `409 ACTION_NOT_ALLOWED`.
- Без авторизации: `401`.

## Реализация

- `C:\work\ausn\ausn-admin-backend\src\main\kotlin\se\exampleorg\ausn\adminbackend\services\OperationProcessesService.kt`
- `C:\work\ausn\ausn-core\src\main\kotlin\se\exampleorg\ausn\integrator\services\operation\OperationSentRestartService.kt`

## Автотесты

Файл: `tests/api/test_admin_operation_processes.py`

| ID | Проверка | Результат | Комментарий |
| --- | --- | --- | --- |
| TC-06 | `FAILED -> INIT` через sent-restart | PASSED | `200`, статус операции в БД стал `INIT`, запись history создана |
| TC-07 | запрет при `status=INIT` | PASSED | `409`, статус операции остался `INIT` |
| TC-08 | без авторизации | PASSED | `401` |
| TC-09 | невалидный токен | PASSED | `401` |

Временные `xfail(strict=True)` и skip-ветки на `500 No static resource`, добавленные на период падения admin-backend -> core, сняты. Повторное появление `500` теперь будет падением теста, а не скрытой блокировкой.

## Регрессия стенда

Предыдущий дефект стенда проявлялся как `500 INTERNAL_SERVER_ERROR` при проксировании admin-backend в core:

```json
{
  "error": "INTERNAL_SERVER_ERROR",
  "message": "I/O error on POST request for \"http://core:8080/api/v1/operations/{operationId}/processes/sent-restart\": null"
}
```

На прогоне 2026-06-19 дефект не воспроизводится: success-сценарий возвращает `200`, негативный бизнес-сценарий возвращает `409`.

## Запуск

```bash
$env:PYTHONUTF8='1'; .venv\Scripts\python.exe -m pytest -m pkausn_1592 -q -s
```

Результат:

```text
4 passed, 1520 deselected in 23.87s
```

Дополнительно:

```bash
$env:PYTHONUTF8='1'; .venv\Scripts\python.exe -m ruff check tests\api\test_admin_operation_processes.py
```

Результат: `All checks passed!`

## Контроль Данных

Автотесты создают операции с префиксом `qa-sent-restart-*` и удаляют их после проверки. Контрольный запрос к БД `core` после прогона вернул пустой список временных операций.
