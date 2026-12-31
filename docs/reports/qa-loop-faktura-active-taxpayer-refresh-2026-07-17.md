# QA loop: повторная синхронизация активных налогоплательщиков с Faktura и core

Дата: 2026-07-17
Режим: `$ausn-qa-loop`, `single-task`
Статус: `DONE_WITH_CONCERNS`

## Контракт и трассировка

Функциональный scope: ежедневная повторная постановка активных клиентов АУСН на синхронизацию с Faktura и core с последующим восстановлением получения событий операций.

Первичный контракт: дополненное описание Jira [PKAUSN-1863](https://jira.example.internal/browse/PKAUSN-1863), переданное владельцем задачи 2026-07-17. По прямому указанию владельца описание задачи имеет приоритет над реализацией: расхождение реализации с ним должно классифицироваться как `product_bug`.

Проверяемые инварианты контракта:

- не реже раза в сутки job выбирает только `IS_IN_AUSN` и `WILL_BE_IN_AUSN`;
- выбранным клиентам одновременно назначаются `faktura_sync_status=PENDING` и `core_sync_status=PENDING`;
- удаляемые и неактуальные для выгрузки записи не изменяются;
- далее применяются существующие отправители: `publishTaxpayersToFaktura` и `taxpayersOnDbo`;
- цель цепочки — после повторной актуализации клиента операция становится доступна через `/operations/events` и проходит обработку ДБО-интегратора.

Вторичные источники и сверка реализации:

- GitLab: [MR !42](https://gitlab.com/example-org/projects/ausn/backend/ausn-dbo-integration/-/merge_requests/42), [commit `cb9de1a`](https://gitlab.com/example-org/projects/ausn/backend/ausn-dbo-integration/-/commit/cb9de1a), [pipeline `2671652108`](https://gitlab.com/example-org/projects/ausn/backend/ausn-dbo-integration/-/pipelines/2671652108);
- SocratiCode и read-only исходники `C:\work\ausn\ausn-dbo-integration`: `FakturaActiveTaxpayersRefreshJob`, `FakturaActiveTaxpayersRefreshService`, существующие отправители Faktura и core;
- Confluence 181504938 и 191365149: общая семантика `PENDING`, `SENT`, `ERROR`.

На дату проверки реализация не противоречит первичному контракту. Технический маркер удаления в текущей реализации — `faktura_fetch_run_id=FOR_DEL`; он используется только как evidence реализации, а не как замена контракту. Очистка `error_message`, no-op для `PENDING/PENDING`, точное время cron, timezone, ShedLock, batch и retry не являются самостоятельными acceptance criteria этой задачи.

## Актуализация источников и индексов

- `scripts\check-mcp-health.cmd` — critical MCP доступны.
- `scripts\update-ausn-sources.cmd` — все 22 зеркала, включая `ausn-dbo-integration`, `up-to-date`; обновлений и повторной индексации из-за них нет.
- SocratiCode: `ausn-dbo-integration`, `ausn-qa-project`, `ausn-autotests` имеют статус `green`; после обращений watcher-ы остановлены.

## Loop ledger

| id | scope | feature | source | source_confidence | user_story | expected_behavior | scenario_type | test_data | current_coverage | status | defect_class | fix | verification | risk | owner_next_step |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QL-001 | active-taxpayer-resynchronization | Текущий активный клиент | Описание Jira PKAUSN-1863, переданное владельцем задачи; product test `FakturaActiveTaxpayersRefreshServiceTest` | primary | Активный текущий клиент должен повторно попасть в оба канала синхронизации | `IS_IN_AUSN`: refresh назначает оба sync-статуса `PENDING` | positive | Arrange product component test | product component tested | TESTED_PASSING | none | Выбранный Kotlin component test включён в opt-in gate | Full unit: 261 passed; targeted cumulative: 27 passed, 1 skipped; реальный Gradle-run не завершился результатом | Не является стендовым E2E | qa |
| QL-002 | active-taxpayer-resynchronization | Будущий активный клиент | Описание Jira PKAUSN-1863, переданное владельцем задачи; product test `FakturaActiveTaxpayersRefreshServiceTest` | primary | Будущий АУСН-клиент также повторно синхронизируется | `WILL_BE_IN_AUSN`: refresh назначает оба sync-статуса `PENDING` | boundary | Arrange product component test | product component tested | TESTED_PASSING | none | Выбранный Kotlin component test включён в opt-in gate | Full unit: 261 passed; targeted cumulative: 27 passed, 1 skipped; реальный Gradle-run не завершился результатом | Не является стендовым E2E | qa |
| QL-003 | active-taxpayer-resynchronization | Неактивный клиент | Описание Jira PKAUSN-1863, переданное владельцем задачи; product test `FakturaActiveTaxpayersRefreshServiceTest` | primary | Клиент вне двух активных статусов не должен быть затронут | Полный снимок релевантных полей записи не меняется | negative | Arrange product component test | product component tested | TESTED_PASSING | none | Выбранный Kotlin component test включён в opt-in gate | Full unit: 261 passed; targeted cumulative: 27 passed, 1 skipped; реальный Gradle-run не завершился результатом | Не является стендовым E2E | qa |
| QL-004 | active-taxpayer-resynchronization | Удаляемый клиент | Описание Jira PKAUSN-1863; secondary: текущий `FOR_DEL`; product test `FakturaActiveTaxpayersRefreshServiceTest` | primary | Удаляемая запись не должна повторно синхронизироваться | Запись с маркером удаления не меняется и не становится кандидатом на `LOAD` | negative | Arrange product component test | product component tested | TESTED_PASSING | none | Выбранный Kotlin component test включён в opt-in gate | Full unit: 261 passed; targeted cumulative: 27 passed, 1 skipped; реальный Gradle-run не завершился результатом | Маркер реализации остаётся secondary evidence | qa |
| QL-005 | active-taxpayer-resynchronization | Повторная отправка в Faktura | Описание Jira PKAUSN-1863; product test `FakturaTaxpayersPublishServiceTest` | primary | После refresh клиент повторно передаётся в Faktura | Component flow проверяет публикацию `PENDING -> POST -> SENT` | async | Независимый Arrange product component test | product component, partial | TESTED_PASSING | none | Selector включён в opt-in gate | Отдельная component-проверка; нет correlation с refresh и `/operations/events` | Не доказывает причинную цепочку от refresh или внешний Faktura | qa |
| QL-006 | active-taxpayer-resynchronization | Повторная отправка в core | Описание Jira PKAUSN-1863; product test `TaxpayersOnDboChunkedJobTest` | primary | После refresh клиент повторно передаётся в core | Component flow проверяет публикацию `PENDING -> Kafka LOAD -> SENT` | async | Независимый Arrange product component test | product component, partial | TESTED_PASSING | none | Selector включён в opt-in gate | Отдельная component-проверка; нет correlation с refresh и Faktura operation | Не доказывает единый сквозной запуск | qa |
| QL-007 | active-taxpayer-resynchronization | Восстановление получения операции | Описание Jira PKAUSN-1863; product tests `FakturaOperationFetchTest`, `FakturaOperationFlowTest` | primary | После повторной актуализации клиентская операция становится доступной ДБО-интегратору | После причинно связанного POST операция доступна в `/operations/events`, сохраняется и имеет подтверждённый downstream effect | async | Нужны связанный Faktura scenario, operation ID и утверждённая downstream-точка | missing | BLOCKED | none | Не реализовано как E2E | Нет доказанной причинной связи `POST taxpayer -> /operations/events` и подтверждённой конечной downstream-точки | Нельзя заменить component flow tests проверкой HTTP 200 или `PENDING` | human |
| QL-008 | active-taxpayer-resynchronization | Регламентный запуск | Описание Jira PKAUSN-1863; `application.yml` и `FakturaActiveTaxpayersRefreshJob.kt` | primary | Refresh выполняется раз в сутки | Статическая проверка связывает `jobs.faktura-refresh-active-taxpayers.cron`, daily default и точную `@Scheduled`-ссылку job; также требует `@SchedulerLock` | regression | Read-only product configuration | static reviewed, partial | TESTED_PASSING | none | `test_active_taxpayer_refresh_has_daily_schedule` | Targeted integration: 1 passed; product gate skipped без opt-in | Не доказывает deployment override, timezone, ShedLock runtime или фактическое суточное срабатывание | qa |

## Выполненный quality gate

Фактические команды Task 4:

```powershell
python -m ruff check src\testing tests\unit\test_product_regression_gate.py tests\integration\test_active_taxpayer_resynchronization.py
python -m ruff format src\testing tests\unit\test_product_regression_gate.py tests\integration\test_active_taxpayer_resynchronization.py --check
python -m pytest tests\unit -q --basetemp=C:\tmp\pytest-active-taxpayer-final-unit
python -m pytest tests\integration\test_active_taxpayer_resynchronization.py -q --basetemp=C:\tmp\pytest-active-taxpayer-final-integration
```

- Ruff check — успешно.
- Ruff format --check — успешно, 4 файла уже отформатированы.
- Full unit — 261 passed после merge с актуальным `develop`.
- Targeted cumulative — 27 passed, 1 skipped; opt-in product gate без `AUSN_QA_RUN_PRODUCT_REGRESSION=true` штатно пропущен.
- `mypy src\testing tests\unit\test_product_regression_gate.py tests\integration\test_active_taxpayer_resynchronization.py` — `Success: no issues found in 3 source files` за 12.6 секунды.

Реальный opt-in Gradle-run выполнялся дважды до исправления runner: первая попытка была прервана внешней средой примерно через 124 секунды, повторная получила внешний timeout через 904 секунды; exit code Gradle не был получен, оставшиеся pytest/Java-процессы потребовали точечной ручной остановки. Это сохранено как provenance исходного дефекта cleanup. В commits `9815777` и `86a7966` реализованы tree-aware завершение процесса и bounded cleanup. Real Windows smoke с `timeout_seconds=10` завершил команду за 13.3 секунды, вернул `ProductRegressionError` только с safe summary, подтвердил `TEMP_CLEANED`, отсутствие процессов с путём временного workspace и чистый `C:\work\ausn\ausn-dbo-integration`. Concern о ручной cleanup устранён runner fix; полный product regression и E2E по-прежнему не имеют результата pass.

## Ограничение и следующий шаг

Контракт, component coverage и статическая конфигурация зафиксированы. Для QL-007 по-прежнему требуются:

1. Faktura emulator/stub, причинно связывающий POST клиента с появлением уникальной операции в `/operations/events`;
2. подтверждённая конечная downstream-точка и способ коррелировать operation ID;
3. успешный opt-in Gradle-run, если нужен свежий исполнимый результат выбранных product tests.

## Текст для журнала времени

Повторно выполнен QA loop по ежедневной повторной синхронизации активных клиентов АУСН. Ledger актуализирован: QL-001–QL-004 имеют product component coverage; QL-005–QL-006 покрыты только отдельными component flow с независимым Arrange; QL-007 остаётся заблокированным без причинной связи POST клиента с `/operations/events` и подтверждённой конечной downstream-точки; QL-008 имеет только static evidence cron/job. Свежий gate после merge с актуальным `develop`: Ruff clean, 261 unit passed, targeted cumulative — 27 passed и 1 opt-in skipped, mypy — `Success: no issues found in 3 source files`. Исторические real Gradle-run завершились без exit code; последующий Windows smoke подтвердил автоматический bounded tree cleanup, safe summary и отсутствие остаточных процессов. Полный product gate не passed. Итог: `DONE_WITH_CONCERNS`.
