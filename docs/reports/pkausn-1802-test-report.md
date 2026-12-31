# PKAUSN-1802: отчёт о тестировании

Дата: 2026-06-24

Статус: DONE_WITH_CONCERNS

## Задача

PKAUSN-1802: формировать входящую сторону для cashless-перевода самому себе внутри банка.

## Источники контракта

- Jira PKAUSN-1802: ожидаются две операции из одного cashless-документа Норвик/Фактура при переводе самому себе внутри банка.
- Сообщение разработчика и тестовые данные `raw_data.json` / `INSERT.json`: `trace_id` во фронте и `id` в core должны строиться как `{client-inn}_{operation.id}_0` и `{client-inn}_{operation.id}_1`.
- `C:\work\ausn\ausn-dbo-integration`, commit `d8e8626`: реализация и продуктовые тесты splitting-сценария.
- SocratiCode по `ausn-dbo-integration`: `OperationFakturaToCoreMapper.kt`, `FakturaOperationPollingService.kt`, `FakturaOperationMappingTest.kt`, `cashless-self-transfer-operation.json`.

## Покрытие

| ID | Сценарий | Проверки | Статус |
| --- | --- | --- | --- |
| TC-1802-01 | Cashless self-transfer Faktura обрабатывается в две операции core и front-module | В `core.operations` создаются две записи с `id = {inn}_{operation.id}_0/1`; в `front-module.operations` создаются две записи с `trace_id = {inn}_{operation.id}_0/1`; `_0` соответствует `INCOMING` стороне на счёте получателя, `_1` соответствует `OUTGOING` стороне на счёте плательщика; сохраняются сумма, ИНН, счета, operation id и даты списания/зачисления | PASSED |

## Изменения в автотестах

- Добавлен интеграционный тест `tests/integration/test_faktura_cashless_self_transfer.py`.
- Добавлены проверки `ausn-core.operations` и `front-module.operations`.
- Добавлен marker `pkausn_1802` в `pytest.ini`.

## Проверки

- `ruff check tests\integration\test_faktura_cashless_self_transfer.py` - PASS.
- `ruff format --check tests\integration\test_faktura_cashless_self_transfer.py` - PASS.
- `mypy tests\integration\test_faktura_cashless_self_transfer.py` - PASS.
- `pytest tests\integration\test_faktura_cashless_self_transfer.py --collect-only -q` - PASS, собран 1 тест.
- `pytest -m pkausn_1802 -v -s` - PASS, выбранный тест PKAUSN-1802 прошёл.
- Cleanup в БД после прогона - PASS, тестовых строк с префиксом `qa-pkausn-1802` не осталось в `front-module.operations`, `ausn-core.operations` и `ausn_dbo_integration.faktura_operations`.

## Ограничения

- При актуализации `C:\work\ausn` два репозитория не были доведены до актуального состояния автоматически: `ausn-admin-bff` недоступен по правам или отсутствует в GitLab, `documentation` имеет diverged history и требует ручного решения merge/rebase.
- Jira development info по GitLab для задачи вернул ошибку/пустые данные, поэтому источником изменения использован найденный локально commit `d8e8626` в `ausn-dbo-integration`.
