# PKAUSN-1807: валютные memo-order операции Faktura/Norvik

Дата: 2026-06-30
Статус loop ledger: DONE_WITH_CONCERNS

## Контрактные источники

- Jira PKAUSN-1807: валютные операции с конвертацией делятся на две операции списания/зачисления; операции без конвертации не делятся; для пустого имени стороны при наличии счета ожидается `"-"`.
- GitLab `ausn-dbo-integration` MR !39: split `memo-order` только при `memoOrder.amount.currency != memoOrder.amount.amountCredit.currency`; для split валюты берутся отдельно из debit/credit веток.
- GitLab `ausn-dbo-integration` MR !40: пустое имя плательщика/получателя в memo-order мапится в `"-"`, если номер счета заполнен.
- SocratiCode / `C:\work\ausn\ausn-dbo-integration`: `FakturaOperationPollingService.kt`, `OperationFakturaToCoreMapper.kt`, `FakturaOperationMappingTest.kt`.
- БД стенда: таблица входа `ausn_dbo_integration.faktura_operations`; результат проверяется в `front-module.operations` и `ausn-core.operations`.

## Expected behavior

1. Memo-order с конвертацией валют создает две операции:
   - incoming: currency `KZT`, foreign amount `3500.00`, amount `527.01`, account `40802398700350125648`, key `<inn>_<operationDocId>_0`;
   - outgoing: currency `CNY`, foreign amount `500.00`, amount `5403.00`, account `40802156300350125646`, key `<inn>_<operationDocId>_1`.
2. Memo-order без конвертации валют создает одну outgoing-операцию:
   - currency `RUB`, foreign amount `NULL`, amount `75000.00`, account `40802810500000017632`, key `<inn>_<operationDocId>_1`;
   - recipient account `47408810100350023432`, recipient name `"-"` при пустом имени во входном JSON.

## Реализованное покрытие

- `tests/integration/test_faktura_currency_operations.py`
  - `TC-1807-01`: conversion memo-order CNY -> KZT публикуется как две операции с разными валютами, суммами, счетами и idempotency key.
  - `TC-1807-02`: same-currency memo-order RUB -> RUB остается одной операцией и мапит пустое имя получателя в `"-"`.
- Добавлены настройки/фикстуры:
  - `DB_NAME_DBO_INTEGRATION`;
  - `DboIntegrationSession`;
  - `dbo_integration_db_session`;
  - pytest marker `pkausn_1807`.
- Postman не обновлялся: проверка является backend DB/Kafka integration path, pytest покрывает первичный контракт напрямую.

## Loop ledger

| Шаг | Статус | Evidence | Примечание |
| --- | --- | --- | --- |
| MCP health | DONE | `check-mcp-health.cmd`: atlassian/gitlab/test_pgdb/socraticode/qa-orchestrator OK | После восстановления VPN Jira/GitLab доступны |
| Source update | DONE_WITH_CONCERNS | `update-ausn-sources.cmd`: 6 updated, 27 up-to-date, 3 failed | `ausn-admin-backend` и `documentation` diverged, `ausn-admin-bff` clone 404/permission |
| SocratiCode indexes | DONE_WITH_CONCERNS | direct MCP `codebase_status/update` | wrapper `check-socraticode-indexes.cmd` был отклонен sandbox-review, индексы релевантных repo обновлены через MCP |
| Jira contract | DONE | PKAUSN-1807 Bug Done, comments with expected behavior | Контракт найден |
| GitLab contract | DONE_WITH_CONCERNS | MR !39/!40 in `ausn-dbo-integration` | global MR list timeout 408, global code search 403; project MR search successful |
| SocratiCode/source contract | DONE | mapper/polling/product tests found | `C:\work\ausn` использован read-only |
| DB schema | DONE | `faktura_operations`, `front-module.operations`, `ausn-core.operations` introspected | Тестовые данные создаются тестом |
| QA implementation | DONE | pytest artifact, DBO fixture/config and marker created | Targeted static checks passed |
| Post-fix retest | DONE | `pytest tests\integration\test_faktura_currency_operations.py -q -m pkausn_1807`: 1 passed in 57.35s | Synthetic DB data cleaned by test |

## Ограничения и риски

- В `C:\work\ausn` не выполнялись destructive-операции для diverged репозиториев; состояние зафиксировано как ограничение.
- При локальном read-only анализе `C:\work\ausn\ausn-core` модель выглядела старше Jira-контракта по `operationIdempotencyKey`, но стенд подтвердил ожидаемые split-ключи в `ausn-core.operations` целевым интеграционным тестом.
- External-write, push, Jira/GitLab comments не выполнялись.

## Проверки

```text
git diff --check: passed
ruff check changed files: passed
mypy changed files: passed
mypy src tests: failed on pre-existing tests/unit/test_admin_auth_fixtures.py __wrapped__ typing errors
pytest PKAUSN-1807: 1 passed in 57.35s
```
