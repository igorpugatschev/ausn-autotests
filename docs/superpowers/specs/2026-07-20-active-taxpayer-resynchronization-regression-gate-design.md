# Составной regression gate повторной синхронизации активных налогоплательщиков

Дата: 2026-07-20

## Цель

Добавить в `ausn-qa-project` детерминированную проверку продуктового покрытия повторной синхронизации активных АУСН-клиентов без ожидания суточного cron, записи в общий стендовый контур и ложного заявления о полном end-to-end сценарии Faktura.

## Источник контракта

- Jira PKAUSN-1863 используется только для traceability требований.
- Первичное ожидаемое поведение подтверждено владельцем задачи: только `IS_IN_AUSN` и `WILL_BE_IN_AUSN` переводятся в `PENDING` по Faktura и core; удаляемые и неактуальные записи не затрагиваются; далее используются штатные отправители Faktura и core.
- Реализация и компонентные проверки подтверждены commit `cb9de1a` и исходниками `C:\work\ausn\ausn-dbo-integration`.
- Внешняя причинная связь `POST taxpayer -> /operations/events` не подтверждена доступным контрактом Faktura и не объявляется покрытой.

## Выбранный подход

Pytest выступает оркестратором составного regression gate. Он не повторяет JPQL или бизнес-фильтры на Python, а запускает выбранные продуктовые Kotlin-тесты `ausn-dbo-integration` в изолированной временной копии исходников.

Исходный каталог `C:\work\ausn\ausn-dbo-integration` используется только для чтения. Перед запуском gate репозиторий копируется во временный каталог, исключая `.git`, `build`, `.gradle` и IDE-артефакты. Gradle получает отдельный `GRADLE_USER_HOME`. Все создаваемые файлы остаются внутри pytest `tmp_path` и удаляются после теста.

## Компоненты

### Манифест gate

Манифест содержит функциональные этапы и точные Gradle test selectors:

1. Refresh selection — активные статусы, оба `PENDING`, исключения и no-op.
2. Faktura publishing — `PENDING -> POST -> SENT`, batching и ошибки.
3. Core publishing — `PENDING -> Kafka LOAD -> SENT`.
4. Operation flow — `/operations/events -> persistence -> publisher`.

Имена этапов описывают функционал и не содержат Jira-номер.

### Runner

Runner:

- проверяет наличие `gradlew.bat` и всех ожидаемых Kotlin test-классов;
- создаёт изолированную копию product repository;
- формирует одну Gradle-команду с точными `--tests` selectors;
- запускает процесс с timeout и захватом stdout/stderr;
- возвращает структурированный результат и понятную диагностическую ошибку;
- не изменяет исходный репозиторий.

Путь исходников задаётся `AUSN_DBO_INTEGRATION_SOURCE`, default — `C:\work\ausn\ausn-dbo-integration`.

### Pytest уровни

Быстрые unit-тесты проверяют manifest, команду, изоляцию копирования, обработку отсутствующих файлов, timeout и ненулевого exit code с подменённым process runner.

Отдельный opt-in regression-тест запускает реальный Gradle gate. По умолчанию он пропускается, если не установлена переменная `AUSN_QA_RUN_PRODUCT_REGRESSION=true`. Это предотвращает случайный тяжёлый запуск в обычном unit-наборе.

### Проверка расписания

Статическая проверка читает product `application.yml` и подтверждает:

- наличие `jobs.faktura-refresh-active-taxpayers`;
- default cron `0 30 0 * * *`;
- наличие `@Scheduled` и `@SchedulerLock` у job.

Она доказывает конфигурацию ежедневного запуска, но не фактический deployment override, timezone JVM или runtime-срабатывание ShedLock.

## Границы доказательства

Gate доказывает, что production-код каждого локально контролируемого перехода покрыт и выполняется в продуктовой тестовой среде. Этапы используют независимый Arrange и поэтому не образуют один коррелированный E2E.

Gate не доказывает:

- что POST клиента причинно открывает конкретную операцию в реальной Faktura;
- фактическое суточное срабатывание scheduler на стенде;
- выбранную конечную downstream-точку за пределами покрытых product flow tests.

Эти ограничения должны остаться в ledger как `DONE_WITH_CONCERNS`/blocked E2E gap.

## Ошибки и диагностика

- Отсутствующий product repository или test class — немедленный fail с точным путём.
- Ненулевой Gradle exit code — fail с командой и последними строками stdout/stderr.
- Timeout — принудительное завершение процесса и отдельное сообщение.
- Нельзя молча переходить к статическому анализу вместо product test execution.

## Изменяемые артефакты

- `src/testing/product_regression_gate.py` — manifest, копирование и запуск gate.
- `tests/unit/test_product_regression_gate.py` — TDD unit-покрытие runner.
- `tests/integration/test_active_taxpayer_resynchronization.py` — opt-in функциональный gate и cron evidence.
- `pytest.ini` — функциональные маркеры без Jira-номера.
- `docs/reports/qa-loop-faktura-active-taxpayer-refresh-2026-07-17.md` — актуализированный ledger и команды запуска.

## Критерии приёмки

1. Unit-тесты доказывают, что исходники `C:\work\ausn` не изменяются и все записи направлены во временный каталог.
2. Opt-in тест запускает утверждённый набор product test classes одной Gradle-командой.
3. Cron evidence проверяет суточный default без ожидания времени.
4. В naming, pytest markers и Allure нет номера Jira.
5. Ruff, mypy, collect-only, unit tests и targeted integration gate проходят.
6. Ledger различает component coverage и незакрытый внешний E2E.
