# QA-TASK-FLOW: PKAUSN-1783 — Отчёт

**Дата:** 2026-06-19
**Задача:** PKAUSN-1783 — Не переводить операции с TAXPAYER_NOT_FOUND сразу в FAILED, если дата входит в период АУСН
**Статус Jira:** In Test

## Источники

- Jira: PKAUSN-1783
- Исходники: `ausn-core` `OperationsRequestService.findOperationsAwaitingRegistration`
- SQL-источник правила периода: `TaxpayerRegistryRepository.findOperationIdsInAusnPeriod`
- Core-тесты: `OperationsServiceTest` сценарии `TAXPAYER_NOT_FOUND` внутри/вне периода АУСН

## Контракт

- Если `RefusalToAccept.reasonCode = TAXPAYER_NOT_FOUND` и `operations.effective_date` входит в период `taxpayer_registry.periods`, операция должна оставаться в `AWAITING_REGISTRATION`.
- Если дата операции вне периода АУСН, сохраняется текущее поведение `FAILED`.

## Тест-кейсы

| ID | Название | Результат | Примечание |
|----|----------|-----------|------------|
| TC-1783-01 | `effective_date` внутри периода АУСН | PASSED | Проверены `AWAITING_REGISTRATION`, `refusal_to_accept`, `error_reasons` |
| TC-1783-02 | `effective_date` вне периода АУСН | PASSED | Проверено постусловие `FAILED` в том же сценарии |

## Запуск

```bash
$env:PYTHONUTF8='1'; .venv\Scripts\python.exe -m pytest -m pkausn_1783 -q -s
```

**Итог:** `1 passed, 1525 deselected in 9.17s`.

Совместный прогон:

```bash
$env:PYTHONUTF8='1'; .venv\Scripts\python.exe -m pytest -m "pkausn_1593 or pkausn_1783" -q -s
```

**Итог:** `5 passed, 1521 deselected in 28.35s`.

## Файлы

- `tests/api/test_operation_taxpayer_not_found_status.py`
- `pytest.ini`
