# EOM Auto-Bind — QA loop ledger

## Источники и состояние preflight

- Traceability: https://jira.example.internal/browse/PKAUSN-1786.
- Основной функциональный контракт: Confluence `195789240`, версия 22.
- Актуальные спорные технические детали: `C:\work\ausn\ausn-core`, commits
  `c8b671be` и merge `b56d2aa8`; human review от 29 июля 2026 года признал
  расхождения вероятным устареванием Confluence.
- Исходники `C:\work\ausn`: 22 репозитория проверены, `updated=0`,
  `up-to-date=22`, `failed=0`.
- SocratiCode: коллекции `ausn-core`, `ausn-front-module`, `ausn-autotests`
  имеют `Status: green`; full reindex завершился `fetch failed` в Qdrant.
  Все watcher-ы остановлены, применён fallback на актуальные локальные файлы.
- Jira на момент анализа: `In Test`, fix version `1.10.0`, компонент
  «АУСН-адаптер :: ФНС коннектор».

## Ledger

| id | scope | feature | source | source_confidence | user_story | expected_behavior | scenario_type | test_data | current_coverage | status | defect_class | severity | severity_reason | recommended_priority | priority_status | priority_confirmed_by | release_impact | workaround | fix | verification | risk | owner_next_step |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QL-001 | EOM Auto-Bind / EventBound / core DB | EOM Auto-Bind lifecycle | Confluence 195789240 §1, §5.1; GitLab `c8b671be:BindPartnerEomService.kt`; Jira traceability | primary | Как core, я запускаю bind-flow для актуального EventBound при выполненных preconditions | Создаётся ровно один `bind_partner_process source=EOM`, связанный с `eom_events`; начальный event NEW переходит в неначальное состояние | positive, async, integration | Два разных валидных синтетических INN; allocator доказывает отсутствие INN во всех затрагиваемых core/front таблицах; pre-cleanup отсутствует; cleanup выполняется только для созданных сценарием exact ids | `test_event_bound_completes_eom_auto_bind` | TESTED_PASS | none | none | none | none | none | not_confirmed | Подтверждён запуск и завершение двух независимых bind-flow | none | Реальный DB/Kafka pytest | Финальный targeted run: `1 passed in 600.77s`; изначально оба event `NEW` и process count 0; для каждого event получен ровно один связанный process `source=EOM`, `reason_code=REGISTRATION`, `status=SUCCESS`, а финальный event не `NEW` | Два scheduler-цикла заняли около 10 минут | monitor |
| QL-002 | EOM Auto-Bind / ausn.bind-partner.in | EOM bind request contract | Confluence 195789240 §3.2; GitLab `c8b671be:BindPartnerEomRequestMessage.kt`; Jira traceability | primary | Как front-module, я получаю полный запрос EOM bind | Request содержит type, id, inn, eventSource=EOM, bindDate, reasonCode, eomToken, eomEventId | positive, contract, integration | Данные QL-001; Kafka wait начинается сразу после обнаружения process event id и до ожидания SUCCESS/inbox/profile | `test_event_bound_completes_eom_auto_bind` | TESTED_PASS | none | none | none | none | none | not_confirmed | Подтверждён межсервисный envelope/body контракт | none | Реальный topic-read через `KafkaCategorizerClient` | Финальный targeted run: оба `BIND_PARTNER_EOM_REQUEST` найдены на первом topic poll в 19:05 и 19:10; проверены все идентификаторы, `reasonCode=REGISTRATION`, `bindDate == eom_events.event_created_at` и точное равенство persisted inbox body реальному Kafka body | Topic API возвращает последние 50 сообщений за poll; ранний wait уменьшает окно гонки | monitor |
| QL-003 | EOM Auto-Bind / result / confirm 4.5 | EOM bind completion ordering | Confluence 195789240 §1.1, §5.1; GitLab `c8b671be`; human review 2026-07-29 | primary | Как core, я подтверждаю EOM только после успешной materialization | До завершения всех событий с одним token они не CONFIRMED; после materialization process SUCCESS и profile BIND | positive, async, integration | Два EventBound с разными INN и одним synthetic token; второй INN до barrier отсутствует в taxpayers_on_dbo; front taxpayer rows; ownership cleanup обеих цепочек | `test_event_bound_completes_eom_auto_bind` | TESTED_PASS | none | none | none | none | none | not_confirmed | Подтверждён детерминированный token barrier и успешная materialization | none | Реальный DB/Kafka pytest | На barrier первый process `SUCCESS`, count 1 и event `PROCESSING`; второй process отсутствует, count 0 и event `NEW`; оба event не `CONFIRMED`. После добавления второго INN в DBO оба process/inbox `SUCCESS`, profiles `BIND`, front flag `false` | Успешный внешний confirm 4.5 не проверяется: synthetic confirmationToken не выдан EOM и может штатно получить ErrorReport; результат confirm не используется как критерий успешности Auto-Bind | monitor |
| QL-004 | EOM Auto-Bind / retry | EOM bind retry and stale result | Confluence 195789240 §4; GitLab `c8b671be`; human review 2026-07-29 | primary | Как core, я повторяю recoverable failure без принятия stale result | FAILED увеличивает retry_attempts и задаёт next_retry_at; retry получает новый event_id; старый result не завершает процесс | negative, async, idempotency, integration | Свободный synthetic INN доказан allocator; core-ready dataset без front taxpayer вызывает FAILED; next_retry_at ускоряется точечным UPDATE owned process по id+INN+FAILED; cleanup только exact owned rows в finally | `test_failed_eom_result_is_retried_with_new_event_id` | TESTED_PASS | none | none | none | none | none | not_confirmed | Подтверждены retry correlation и защита от stale result | none | Реальный DB/Kafka pytest | Финальный targeted run: `1 passed in 527.42s`; FAILED имел retry_attempts>=1, last_failure_reason и next_retry_at; retry сохранил process id и получил новый event_id; stale COMPLETED со старым id отправлен в реальный `ausn.bind-partner-out` (offset 443), после 20 секунд process остался non-SUCCESS с новым id | Scheduler может пропустить 360-секундное окно; быстрые попытки могут перейти PROCESSING→FAILED между poll; Confluence document debt по event_id | monitor |
| QL-005 | EOM Auto-Bind / retry deadline | EOM bind terminal expiry | Confluence 195789240 §4.8, §5.6; GitLab `c8b671be` | primary | Как core, я прекращаю bind после истечения 14-дневного deadline | Process и event становятся EXPIRED, event archived, profile остаётся NOT_BIND, confirmed_at отсутствует | boundary, negative, async, integration | Collision-safe synthetic INN; DB-first EventBound PROCESSING и единственный process source=EOM/status=FAILED/retry_attempts=4 с прошедшими next_retry_at и retry_deadline_at; cleanup exact owned INN/event id | `test_eom_bind_expires_after_retry_deadline` | TESTED_PASS | none | none | none | none | none | not_confirmed | Подтверждено прекращение retry без ложного confirm | none | Реальный DB/scheduler pytest | Targeted PASS: `1 passed in 49.73s`; process стал EXPIRED, retry_attempts=5, finished_at и last_failure_reason заполнены; event EXPIRED/archived=true/confirmed_at=NULL; profile NOT_BIND; process count=1 | Зависимость от периодического scheduler | monitor |
| QL-006 | EOM Auto-Bind / deduplication | EventBound deduplication | Confluence 195789240 §5.1; GitLab `c8b671be:BindPartnerEomService.kt` | primary | Как core, я оставляю актуальным только новейший EventBound по INN | Старое событие и активный EOM process становятся CANCELED; новый event получает единственный process | boundary, idempotency, async, integration | Collision-safe synthetic INN; old PROCESSING event/process и более новый NEW event с детерминированным event_created_at; состояние old event CANCELED после capture зафиксировано DB fixture, поскольку EOM получает stream по внешнему API; front taxpayer не создаётся; cleanup обеих owned цепочек | `test_newer_event_bound_cancels_obsolete_process` | TESTED_PASS | none | none | none | none | none | not_confirmed | Подтверждены отмена obsolete process и единственность нового process | none | Реальный DB/scheduler pytest downstream от capture | Targeted PASS: `1 passed in 288.87s`; old process CANCELED с literal reason, old event CANCELED/archived; new event PROCESSING, новый source=EOM process связан exact eom_event_id и count=1 | Сам переход old event в CANCELED подготовлен как post-capture fixture: публичной test-boundary для подачи EOM stream нет; scheduler job ordering | monitor |

## Document debt

Confluence требует актуализации по четырём деталям финальной реализации:

1. новый `event_id` на retry и игнорирование stale result;
2. установка profile `BIND` после `COMPLETED`;
3. фактический тип `bind_partner_process.id = bigint`;
4. обязательный `eomEventId` в Kafka request DTO.

Это не блокирует тестирование после human review, но остаётся остаточным риском
traceability. External-write в Confluence/Jira без отдельного approval не выполняется.

## Итог QA-TASK-FLOW

Статус: `DONE_WITH_CONCERNS`.

### Maintenance goal 2026-07-30

- Happy path после отделения внешнего confirmation от критерия успешности Auto-Bind:
  `PASSED` (`1/2` затронутых сценариев в совместном targeted run).
- Cleanup исправлен точечным удалением owned `markup_items`,
  `operations_to_reprocess` и `operations` по `front_taxpayer_id` до удаления taxpayer.
- Попытка перевести deduplication с synthetic DBO row на существующий DBO-eligible INN
  отклонена итоговым review: такой fixture нарушает ownership и способен изменить shared
  profile/front-state. Небезопасная правка удалена.
- Targeted deduplication retest экспериментальной правки: `FAILED in 382.81s`. Graylog подтвердил, что scheduler
  отменил obsolete process (`count=1`), но создание нового процесса было заблокировано
  активным manual-unbind process; на следующем цикле event отменён как already bound.
  Повторный интеграционный прогон не выполнялся из-за исчерпания single-task бюджета.
- Быстрые проверки финального состояния: Ruff check/format, mypy и collect-only — PASS.
- Итог maintenance goal: `DONE_WITH_CONCERNS`; продуктовый дефект не подтверждён,
  устойчивый DBO fixture требует согласованных стабильных тестовых данных.

- QL-001–QL-006 реализованы и подтверждены отдельными targeted-прогонами на
  текущей линии коммитов; QL-005/QL-006 дополнительно прошли совместно:
  `2 passed in 532.43s`.
- Единый финальный прогон четырёх Kafka-тестов остановлен по прямому указанию
  пользователя и не учитывается как PASS.
- Свежие быстрые проверки HEAD: Ruff check — PASS, Ruff format — PASS,
  collect-only — 4 теста, `git diff --check origin/develop...HEAD` — PASS.
- Интеграционные concern: нестабильный периодический scheduler; ограниченное
  окно последних 50 Kafka-сообщений; QL-006 проверяет downstream после capture,
  поскольку публичная test-boundary внешнего EOM stream не найдена.
- Инфраструктурный concern: обновление SocratiCode завершалось `fetch failed`;
  поиск по существующим green-коллекциям работал, watcher-ы остановлены.
- Push, merge, Jira/GitLab/Confluence comments и другие external-write не
  выполнялись.

## Краткий отчёт для журнала учёта времени

**PKAUSN-1786 — Привязка через ЕОМ.** Актуализированы 22 репозитория ПК АУСН
(все up-to-date), проверены Jira/Confluence/GitLab/SocratiCode и разрешён
document debt в пользу более новой merged-реализации. Спроектированы и
реализованы четыре Kafka/PostgreSQL pytest-сценария для happy path, DTO и token
barrier, retry с новым `event_id` и stale result, retry deadline и
deduplication. Выполнены targeted-прогоны, post-fix retest, статические проверки,
review/fix-rounds и актуализация loop ledger. Итог: `DONE_WITH_CONCERNS`;
external-write не выполнялся.
