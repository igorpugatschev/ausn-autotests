# QA-TASK-FLOW: PKAUSN-1705 — Отчёт

**Дата:** 2026-06-15  
**Задача:** core: Таблица "История процессов"  
**Статус Jira:** In Test  
**Источник контракта:** Confluence pageId=191365972  

## Проверяемое Поведение

В Core должна существовать таблица истории процессов для хранения статусных переходов по процессам, включая `UNBIND_PARTNER_MANUAL` и `UNBIND_PARTNER_AUTO`.

## Источники

- Jira PKAUSN-1705 и комментарий QA: проверить записи с типами `UNBIND_PARTNER_MANUAL` / `UNBIND_PARTNER_AUTO`.
- Confluence pageId=191365972.
- `ausn-core` migration `V87__create_process_history_table.sql`.

## Важное Расхождение

Confluence/Jira описывают таблицу как `processes_history`, но в реализации и на стенде таблица называется `process_history`. Отдельно существует `operations_history`, это другая таблица для операций и отмен операций.

## Тесты

Файл: `tests/api/test_admin_operation_processes.py`

| ID | Название | Результат | Примечание |
|----|----------|-----------|------------|
| TC-1705-01 | `process_history` содержит обязательные поля контракта | PASSED | Схема на стенде подтверждена |
| TC-1705-02 | UNBIND_PARTNER_AUTO/MANUAL пишутся в `process_history` | SKIPPED | На стенде нет таких записей |

## Запуск

```bash
.venv\Scripts\python.exe -m pytest tests\api\test_admin_operation_processes.py::TestProcessHistory -q
```

Итог узкого прогона: `1 passed`, `1 skipped`.
