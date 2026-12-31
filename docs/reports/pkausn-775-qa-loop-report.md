# PKAUSN-775 QA loop report

Дата: 2026-07-03
Режим: single-task
Итоговый статус: DONE_WITH_CONCERNS

## Контрактные источники

- Jira PKAUSN-775: "Обработка 500 ошибок от ФНС", статус `In Test`, актуальная редакция описания от 2026-07-02, QA назначен 2026-07-03.
- GitLab `example-org/projects/ausn/backend/ausn-core`, MR !590 `PKAUSN-775: Обработка 500 ошибок от ФНС`, merged в `develop` 2026-07-03, merge commit `c7442c9e0d77b9bf582c0855044f01dc75e0fe91`.
- SocratiCode `C:\work\ausn\ausn-core`: индекс green, incremental update после актуализации источников выполнен 2026-07-03, watcher остановлен.
- DB `core`: `message_requests` содержит `retry_attempts`, `next_retry_at`, `retry_deadline_at`, индекс `idx_message_requests_status_next_retry_at`; Liquibase changeset `2026-06-30__add-message-requests-retry-state.xml` выполнен.
- Локальные исходники `C:\work\ausn\ausn-core` read-only: `AbstractRequestService`, `AusnMessageService`, `MessageRequestRetryService`, `RequestServiceJob`, status request services, миграция и product unit tests.

## User story и expected behavior

При транспортной ошибке ФНС во время опроса результата по `messageId` система не должна вводить пользователя в неактуальный финальный бизнес-статус.

Для штатных status-get запросов с регулярной status-job: старый `message_request` закрывается техническим `ERROR`, response/error body сохраняется, бизнес-сущность остаётся в processing-состоянии, следующий запуск штатной status-job создаёт новый status request и новый `messageId`.

Для не-статусных запросов и status-запросов без штатной job: сохраняется retry по старому `messageId` через `PROCESSING_RETRY_PENDING`, `retryAttempts`, `nextRetryAt`, `retryDeadlineAt`; при исчерпании retry `message_request` переводится в финальный `ERROR`.

Per-message Fault внутри успешного `GetMessagesResponse` не является транспортной ошибкой всего вызова ФНС и обрабатывается текущей бизнес-логикой.

## План покрытия

- Проверить, что продуктовый MR добавил схему retry-состояния в `message_requests` и стенд применил миграцию.
- Проверить существующее покрытие: SocratiCode нашёл unit-тесты `AbstractRequestServiceTest`, `MessageRequestServiceTest`, `MessageRequestRetryPropertiesTest` в `ausn-core`.
- Добавить read-only pytest DB-contract на миграцию и индекс, потому что это стабильная внешняя проверка без небезопасной имитации ФНС.
- Не добавлять E2E fault-injection test без контролируемого способа вызвать HTTP 500/timeout/connection_error от ФНС на стенде.

## Loop ledger

| id | scope | feature | source | source_confidence | user_story | expected_behavior | scenario_type | test_data | current_coverage | status | defect_class | fix | verification | risk | owner_next_step |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QL-775-01 | PKAUSN-775 / штатные status-get | FNS status eventual consistency | Jira PKAUSN-775; GitLab MR !590; SocratiCode `AbstractRequestServiceTest` | primary | Как пользователь, я не должен видеть финальную бизнес-ошибку из-за временной транспортной ошибки ФНС при опросе статуса | Для status-get с regular job `CONNECTION_ERROR` закрывает только `message_request` как `ERROR`, бизнес-сущность остаётся processing для следующей status-job | regression | Product unit tests; DB schema check | covered_by_product_tests; db_contract_added | DONE_WITH_CONCERNS | none | Добавлен DB-contract pytest на retry-схему `message_requests`; E2E fault injection не добавлен без безопасного стендового механизма | `pytest tests\db\test_message_request_retry_state.py -v`: 1 passed; `pytest -m pkausn_775 --collect-only -q`: 1 selected | Нет безопасной live-имитации ФНС 500/timeout без отдельного стендового механизма | qa |
| QL-775-02 | PKAUSN-775 / не-статусные requests | Message request retry by old messageId | Jira PKAUSN-775; GitLab MR !590; `MessageRequestRetryService` | primary | Как backend, я повторно опрашиваю старый messageId там, где новый запрос небезопасен или не предусмотрен status-job | Используется `PROCESSING_RETRY_PENDING`, `retryAttempts`, `nextRetryAt`, `retryDeadlineAt`; после исчерпания retry `message_request` становится `ERROR` | regression | Product unit tests; DB schema check | covered_by_product_tests; db_contract_added | DONE_WITH_CONCERNS | none | Добавлен DB-contract pytest на колонки, индекс и changeset | `ruff check` passed; `ruff format --check` passed; targeted pytest: 1 passed | Live retry зависит от контролируемого FNS fault и scheduler timing | qa |
| QL-775-03 | PKAUSN-775 / DB migration | message_requests retry state | Liquibase migration; DB `core`; GitLab changed files | primary | Как QA, я проверяю, что стенд поддерживает retry-состояние на уровне БД | В `message_requests` есть `retry_attempts integer default 0 not null`, `next_retry_at timestamptz`, `retry_deadline_at timestamptz`, индекс `(status,next_retry_at)`, changesets 1-4 выполнены | positive | Read-only SELECT через `core_db_session` | missing -> covered | RETESTED_PASS | none | Добавлен `tests/db/test_message_request_retry_state.py` | `pytest tests\db\test_message_request_retry_state.py -v`: 1 passed; DB SELECT через MCP подтвердил схему | Зависит от доступности DB `core` | agent |

## Изменённые QA-артефакты

- `tests/db/test_message_request_retry_state.py` - новый read-only DB-contract pytest для PKAUSN-775.
- `pytest.ini` - добавлен маркер `pkausn_775`.
- `docs/reports/pkausn-775-qa-loop-report.md` - loop ledger и отчёт.

## Ограничения

- `C:\work\ausn` актуализирован с ограничениями: `ausn-core` и `ausn-frontend` обновились, 18 репозиториев были up-to-date, `ausn-admin-backend` и `documentation` не обновлены из-за diverged branches при `git pull --ff-only`.
- Индексы SocratiCode обновлены для фактически обновлённых `ausn-core`, `ausn-frontend` и контрольного `ausn-autotests`; watcher-ы остановлены.
- Jira development panel через Atlassian не вернул связанные dev objects, но Jira comments и GitLab MCP подтвердили MR !590 и commits.
- E2E live-проверка транспортной ошибки ФНС не реализована: нет подтверждённого безопасного способа вызвать HTTP 500/timeout/connection_error от ФНС без внешнего fault-injection механизма и отдельного approval.

## Краткий отчёт для журнала времени

PKAUSN-775: изучены Jira/GitLab/SocratiCode/DB источники по обработке транспортных ошибок ФНС, актуализированы источники ПК АУСН с ограничениями, обновлены индексы SocratiCode для `ausn-core`, `ausn-frontend`, `ausn-autotests`, watcher-ы остановлены. Создан QA loop ledger, проверено существующее product unit coverage в `ausn-core`, добавлен read-only pytest DB-contract на retry-схему `message_requests` и маркер `pkausn_775`. Выполнены `ruff check`, `ruff format --check`, `pytest -m pkausn_775 --collect-only -q`, targeted pytest: 1 passed. Итог: DONE_WITH_CONCERNS; риск: live E2E transport fault injection недоступен без отдельного стендового механизма/approval.
