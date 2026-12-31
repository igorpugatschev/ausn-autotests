# QA loop: PKAUSN-1766

**Дата:** 2026-06-30
**Режим:** `$ausn-qa-loop` / `single-task`
**Задача:** PKAUSN-1766 — гонка отвязки и привязки
**Текущий статус:** DONE_WITH_CONCERNS

## Источники контракта

- Jira PKAUSN-1766: Bug, High, status `In Test`, fix version `1.8.0`, описание ссылается на Confluence page `195788891`.
- Confluence `195788891`: "Гонка автопривязки и отвязки через external", version 3, primary expected behavior и обязательные тест-кейсы 1-7.
- GitLab `example-org/projects/ausn/backend/ausn-core` MR `!569`: merged в `develop` 2026-06-26, merge commit `e9f525cf900219d2763179206762e2c87e92a0f9`.
- SocratiCode `C:\work\ausn\ausn-core`: найден `AutoUnbindService.shouldSkipExternalAutoUnbindWithoutActualSuccessfulBind` и продуктовые unit-тесты guard-а.
- БД `core` / `ausn-core`: таблица `bind_partner_process` есть, поля соответствуют контракту.
- Pasted QA scenarios: `PKAUSN-1766_QA_bind_partner_scenarios` из локального attachment, used as secondary scenario checklist.

## Актуализация источников и индексов

- `.\scripts\check-mcp-health.cmd`: MCP доступны, включая `atlassian`, `gitlab`, `test_pgdb`, `socraticode`.
- `.\scripts\update-ausn-sources.cmd`: 33 репозитория `C:\work\ausn` актуальны, 3 не обновлены через штатный fast-forward: `ausn-admin-backend`, `ausn-admin-bff`, `documentation`.
- SocratiCode `codebase_update`: `C:\work\ausn\ausn-core`, `C:\work\ausn\ausn-autotests`, `C:\work\ausn\ausn-api`, `ausn-qa-project` — `0 added, 0 updated, 0 removed`.

## План покрытия

| id | scope | feature | source | source_confidence | user_story | expected_behavior | scenario_type | test_data | current_coverage | status | defect_class | fix | verification | risk | owner_next_step |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QL-001 | PKAUSN-1766 / external TAXPAYER_NOT_BOUND | External auto-unbind guard | Confluence 195788891 + pasted scenario 5 | primary | Как core, я не запускаю auto-unbind по external TAXPAYER_NOT_BOUND, если bind-процессов нет | auto_unbind_process не создаётся, профиль остаётся `AUSN_CLIENT/BIND`, event закрывается `SUCCESS` | negative, async, regression | synthetic INN `99001766%`, open taxpayer_registry period, no bind process | missing | RETESTED_PASS | none | новый pytest `test_auto_unbind_bind_partner_guard.py`; pytest marker `pkausn_1766` | ожидание cron AutoUnbindJob до 330s | agent |
| QL-002 | PKAUSN-1766 / external TAXPAYER_NOT_BOUND | External auto-unbind guard | Confluence 195788891 + pasted scenario 5 | primary | Как core, я игнорирую `FAILED` bind как доказательство успешной привязки | auto_unbind_process не создаётся, профиль не меняется, event `SUCCESS` | negative, async, regression | synthetic INN, current `bind_partner_process=FAILED` | missing | RETESTED_PASS | none | новый pytest matrix-case | ожидание cron AutoUnbindJob до 330s | agent |
| QL-003 | PKAUSN-1766 / external TAXPAYER_NOT_BOUND | External auto-unbind guard | Confluence 195788891 + pasted scenario 5 | primary | Как core, я игнорирую `PROCESSING` bind как доказательство успешной привязки | auto_unbind_process не создаётся, профиль не меняется, event `SUCCESS` | negative, async, regression | synthetic INN, current `bind_partner_process=PROCESSING` | missing | RETESTED_PASS | none | новый pytest matrix-case | ожидание cron AutoUnbindJob до 330s | agent |
| QL-004 | PKAUSN-1766 / external TAXPAYER_NOT_BOUND | External auto-unbind guard | Confluence 195788891 + pasted scenario 6 | primary | Как core, я запускаю external auto-unbind, если в текущем периоде был `SUCCESS` bind | создаётся `auto_unbind_process` source `EXTERNAL_REQUEST`, профиль `IS_NOT_AUSN_CLIENT/NOT_BIND` | positive, async, regression | synthetic INN, current `bind_partner_process=SUCCESS`, `updated_at <= received_at` | missing | RETESTED_PASS | none | новый pytest positive case | ожидание cron AutoUnbindJob до 330s | agent |
| QL-005 | PKAUSN-1766 / period boundary | External auto-unbind guard | Confluence 195788891 + pasted scenario 7 | primary | Как core, я учитываю только текущий открытый период | `SUCCESS` только прошлого периода не разрешает auto-unbind | boundary, negative, async | synthetic INN, previous closed period SUCCESS, current open period without SUCCESS | missing | RETESTED_PASS | none | новый pytest matrix-case | ожидание cron AutoUnbindJob до 330s | agent |
| QL-006 | PKAUSN-1766 / force-bind lifecycle | Force bind process model | Confluence 195788891 + pasted scenario 1 | primary | Как QA, я подтверждаю, что force-bind создаёт и ведёт bind-процесс | endpoint создаёт `source=FORCE`, затем `PROCESSING/SUCCESS` после ответа ФНС | positive, async | нужен управляемый успешный ответ ФНС или tooling trigger результата | partial | DONE_WITH_CONCERNS | environment_issue | не автоматизируется без управляемого ФНС response в QA loop; покрытие продукта есть в MR !569, QA добавляет FORCE SUCCESS guard | внешний ответ ФНС не контролируется из QA-фреймворка | qa |
| QL-007 | PKAUSN-1766 / force-bind success counted | External auto-unbind guard | Confluence 195788891 mandatory case 7 | primary | Как core, я учитываю successful force-bind при решении external guard | `SUCCESS source=FORCE` в текущем периоде разрешает auto-unbind | positive, async, regression | synthetic INN, `bind_partner_process source=FORCE status=SUCCESS` | missing | RETESTED_PASS | none | новый pytest positive case | ожидание cron AutoUnbindJob до 330s | agent |
| QL-008 | PKAUSN-1766 / received_at race | External auto-unbind guard | pasted scenario 8 + GitLab MR !569 service diff | secondary | Как core, я не даю SUCCESS bind, появившемуся после received_at, разрешать старое external-событие | если `bind_partner_process.updated_at > unbind_auto_events.received_at`, auto-unbind не создаётся | boundary, negative, async | synthetic INN, current `SUCCESS`, `updated_at > received_at` | missing | RETESTED_PASS | none | новый pytest matrix-case | сценарий уточнён GitLab реализацией `hasLatestSuccessfulBindAtOrBefore` | agent |

## Изменяемые артефакты

- `tests/api/test_auto_unbind_bind_partner_guard.py` — новый DB-first pytest для external guard.
- `pytest.ini` — marker `pkausn_1766`.
- `docs/reports/pkausn-1766-qa-loop-report.md` — этот ledger/report.

Postman не обновляется: сценарии асинхронные DB-first, pytest является первичным артефактом, существующие Postman manual-checklists по UC-24 остаются вторичными.

## Проверки

Факт:

```powershell
.venv\Scripts\python.exe -m ruff check tests/api/test_auto_unbind_bind_partner_guard.py
.venv\Scripts\python.exe -m pytest tests/api/test_auto_unbind_bind_partner_guard.py --collect-only -q
.venv\Scripts\python.exe -m pytest tests/api/test_auto_unbind_bind_partner_guard.py -m pkausn_1766 -v
```

Результат: `ruff check` passed, `collect-only` collected 2 tests, targeted pytest `2 passed in 356.70s`.
Проверка очистки данных: в `profiles`, `taxpayer_registry`, `taxpayers_on_dbo`, `bind_partner_process`, `unbind_auto_events`, `auto_unbind_processes` по `inn like '99001766%'` осталось 0 строк.

## Решение по статусу

Итог: `DONE_WITH_CONCERNS`.

Причины concerns:

- `C:\work\ausn` не полностью обновлён штатным `git pull --ff-only`: 3 нерелевантных для PKAUSN-1766 репозитория требуют ручного решения по divergent/missing state.
- Полный lifecycle force-bind с успешным ответом ФНС не автоматизирован в этом QA loop без управляемого ответа ФНС; покрыт продуктовым MR, а QA-проверка добавляет проверку, что `source=FORCE status=SUCCESS` учитывается external guard-ом.
