# PKAUSN-1664 — QA loop report

Дата: 2026-07-16  
Режим: `single-task` после снятия ограничения read-only  
Итоговый статус: `DONE_WITH_CONCERNS`

## Источники контракта

- Jira PKAUSN-1664 и связанный продуктовый риск PKAUSN-1887.
- Confluence, страница 191365910, версия 16: повтор отмены изменения объекта налогообложения.
- `C:\work\ausn\ausn-api\admin-backend\openapi.yaml` и OpenAPI `ausn-core`.
- Реализация `ausn-core`, commit `387020f7`, и `TaxObjectChangeCancelRestartControllerTest`.
- Проверенные исходники ПК АУСН актуальны; SocratiCode использован для поиска реализации и покрытия.

Контрактный риск: Jira, Confluence, реализация и продуктовый тест относят создание нового `cancel_document` к `tax-object-change-cancel/restart`, тогда как описания типов процессов в OpenAPI меняют местами смысл `tax-object-change` и `tax-object-change-cancel`. Поэтому реализовано только безопасное негативное покрытие без вызова успешного FNS-сценария.

## Реализованные сценарии

В `tests/api/test_admin_taxpayer_process_restarts.py` добавлены три изолированных сценария:

1. `404`, если процесс изменения объекта налогообложения отсутствует.
2. `409`, если процесс в `ERROR`, но документ отмены отсутствует; дополнительно проверяется отсутствие созданных документов.
3. `409`, если последний документ отмены находится в `INIT`; проверяется выбор именно последней записи и отсутствие побочного создания документа.

Тестовые данные создаются под уникальный ИНН непосредственно перед сценарием и удаляются в `finally`.

## Loop ledger

| id | scope | feature | source | source_confidence | user_story | expected_behavior | scenario_type | test_data | current_coverage | status | defect_class | fix | verification | risk | owner_next_step |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QL-1664-01 | PKAUSN-1664 / `POST .../tax-object-change-cancel/restart` | Повтор отмены изменения объекта налогообложения | Jira, Confluence 191365910 v16, `ausn-core` commit `387020f7` | primary | Администратор повторяет отмену для налогоплательщика без исходного процесса | При отсутствии процесса API возвращает `404` | negative, regression | Уникальный ИНН; предварительная и финальная очистка связанных записей | covered | BLOCKED | environment_issue | Добавлен pytest-сценарий без изменения продукта | Собран; live-run пропущен из-за отсутствия admin-auth | Поведение на стенде не подтверждено | qa |
| QL-1664-02 | PKAUSN-1664 / `POST .../tax-object-change-cancel/restart` | Проверка допустимости повтора отмены | Jira, Confluence 191365910 v16, продуктовый controller test | primary | Администратор повторяет отмену для процесса `ERROR`, у которого нет cancel document | API возвращает `409` и не создаёт cancel document | negative, regression | Процесс `ERROR` без cancel document; точечный cleanup | covered | BLOCKED | environment_issue | Добавлены API- и DB-assertions | Собран; live-run пропущен из-за отсутствия admin-auth | Поведение на стенде не подтверждено | qa |
| QL-1664-03 | PKAUSN-1664 / `POST .../tax-object-change-cancel/restart` | Выбор последней попытки отмены | Реализация `ausn-core` и `TaxObjectChangeCancelRestartControllerTest` | primary | Администратор повторяет отмену при нескольких cancel document | Если последняя отмена имеет статус `INIT`, API возвращает `409` и не создаёт новую запись | negative, boundary, regression | Процесс и несколько cancel document с управляемым временем; точечный cleanup | covered | BLOCKED | environment_issue | Добавлен сценарий порядка записей и DB-assertions | Собран; live-run пропущен из-за отсутствия admin-auth | Не проверена конкуренция параллельных запросов | qa |
| QL-1664-04 | PKAUSN-1664 / успешный restart | Создание новой попытки отмены и FNS-взаимодействие | Jira и Confluence против описаний OpenAPI; PKAUSN-1887 | conflict | Администратор повторяет завершившуюся ошибкой отмену | Для последней неуспешной отмены создаётся новая попытка и корректно выполняется асинхронное FNS-взаимодействие | positive, async, idempotency | Требуется безопасный FNS stub и управляемая очистка async-артефактов | missing | BLOCKED | contract_conflict | Не реализовано до согласования OpenAPI и PKAUSN-1887 | Не запускалось | Возможен внешний FNS side effect и рассинхронизация уведомлений | human |

## Проверки

- Collection: `pytest -m pkausn_1664 --collect-only -q` — собрано 3 теста.
- Live: `pytest -m pkausn_1664` — 3 теста пропущены, поскольку в окружении отсутствует admin-auth.
- `ruff check`, `ruff format --check` и `mypy` для изменённых артефактов — успешно.

## Остаточные риски и следующий шаг

- Для positive-path нужен согласованный приоритет Jira/Confluence/реализации над ошибочными описаниями OpenAPI либо исправление OpenAPI.
- Требуется решение по PKAUSN-1887 и безопасный FNS stub; до этого успешный restart и async/idempotency не автоматизируются.
- После выдачи admin-auth необходимо повторить live-run трёх реализованных тестов.

## Журнал времени

PKAUSN-1664 — 0,2 ч: сверка контракта и рисков, реализация трёх безопасных негативных сценариев, статические проверки и попытка стендового запуска.
