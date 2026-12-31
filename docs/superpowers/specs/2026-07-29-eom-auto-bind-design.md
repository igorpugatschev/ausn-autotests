# EOM Auto-Bind: дизайн QA-покрытия

## Контекст и границы

Функциональный scope — обработка `EventBound` в `ausn-core`:

1. сохранение события в `eom_events`;
2. создание `bind_partner_process` с `source=EOM`;
3. отправка `BIND_PARTNER_EOM_REQUEST` во front-module;
4. обработка `BIND_PARTNER_EOM_RESULT`;
5. завершение процесса, retry/expiry и подтверждение EOM-токена методом 4.5.

Traceability: Jira PKAUSN-1786. Jira используется только как источник происхождения требований.

Основной контракт: Confluence page `195789240`, версия 22, «Привязка через ЕОМ».
Дополнительные доказательства: итоговый commit `c8b671be` в `C:\work\ausn\ausn-core`,
SocratiCode и схема БД тестового стенда. `C:\work\ausn` используется только для чтения после
штатной актуализации.

Изменения ограничиваются `ausn-qa-project`. Push, Jira/GitLab/Confluence comments и
другие external-write действия не входят в scope.

## Выбранный подход

Добавить целевые интеграционные pytest в функциональный модуль
`tests/kafka/test_eom_auto_bind.py`. Тесты работают через публично наблюдаемые границы
системы: Kafka и таблицы test DB. Они не вызывают внутренние Kotlin-сервисы и не
копируют unit-тесты `ausn-core`.

Каждый сценарий:

- создаёт уникальный синтетический INN и EOM identifiers;
- готовит минимальные записи в core DB;
- публикует или ожидает Kafka-сообщение;
- проверяет устойчивое состояние процесса и события;
- удаляет только созданные им записи в `finally`/fixture teardown.

Postman-артефакты не создаются: сценарии требуют Kafka, нескольких БД и ожидания
фоновых job; автоматическая HTTP-коллекция исказила бы исполняемый контракт.

## Матрица сценариев

### QL-001 — создание EOM bind-процесса

Для актуального `EventBound` при выполненных preconditions core создаёт
`bind_partner_process(source=EOM)`, связывает его с `eom_events` и переводит событие
из `NEW` в обрабатываемое состояние.

Проверяются поля, однозначно заданные контрактом: `source`, `eom_event_id`, `inn`,
`bind_date`, `reason_code`, lifecycle status.

### QL-002 — контракт исходящего Kafka request

Core отправляет `BIND_PARTNER_EOM_REQUEST` с `id`, `inn`, `eventSource=EOM`,
`bindDate`, `reasonCode` и `eomToken`. Проверка выполняется на реальном сообщении
тестового Kafka-топика. Для retry проверяется новый `event_id`; результат предыдущей
попытки не должен завершать текущий процесс.

### QL-003 — успешный result и порядок confirm

До `BIND_PARTNER_EOM_RESULT(COMPLETED)` событие не становится `CONFIRMED`.
После успешного результата процесс становится `SUCCESS`; confirm 4.5 разрешается
только когда все события общего confirmation token готовы.

Профиль не становится `BIND` до результата `COMPLETED` и становится `BIND` после
успешного завершения процесса.

### QL-004 — FAILED и retry eligibility

`BIND_PARTNER_EOM_RESULT(FAILED)` не приводит к confirm 4.5. Процесс сохраняет
неуспешный статус, увеличивает `retry_attempts` и получает `next_retry_at`.
Следующая попытка использует новый `event_id`; запоздалый result предыдущей попытки
игнорируется.

### QL-005 — deadline expiry

После `bind_date + 14 дней` незавершённый процесс становится `EXPIRED`, связанное
EOM-событие становится `EXPIRED` и архивируется; confirm 4.5 не отправляется.

### QL-006 — дедупликация актуального EventBound

Более новое актуальное событие по тому же INN отменяет старое событие и связанный
активный EOM bind-процесс. Повторная обработка одного и того же события не создаёт
второй процесс.

## Приоритет источников и document debt

Human review от 29 июля 2026 года подтвердил, что расхождения могут быть следствием
устаревания Confluence. Страница ТЗ обновлена 18 июня 2026 года, а итоговая
реализация смержена в `ausn-core/develop` 28 июля 2026 года. Поэтому для спорных
технических деталей актуальным контрактом считается финальный merged GitLab code
`c8b671be`/`b56d2aa8`:

1. каждый retry получает новый `event_id`, stale result игнорируется;
2. `profiles.bind_status=BIND` устанавливается после `COMPLETED`;
3. `bind_partner_process.id` имеет фактический тип `Long`;
4. request DTO содержит обязательный `eomEventId`.

В ledger эти расхождения фиксируются как document debt с
`source_confidence=secondary`, ссылками на Confluence и GitLab и рекомендацией
актуализировать ТЗ. Они больше не блокируют assertions.

## Структура изменений

- `tests/kafka/test_eom_auto_bind.py` — сценарии lifecycle core/Kafka.
- `tests/kafka/conftest.py` — только если существующих DB/Kafka fixtures недостаточно;
  общие fixtures не меняются без отдельного stop/review.
- `docs/reports/pkausn-1786-qa-loop-report.md` — единый loop ledger, источники,
  результаты запусков, конфликты и остаточные риски.

## Ошибки, ожидания и очистка

Ожидания ограничены явным timeout и при падении выводят только безопасные
идентификаторы теста и последние статусы. Raw payload, connection strings,
персональные данные и секреты в отчёт не попадают.

Если job/feature flag недоступны, сценарий классифицируется как
`environment_issue`, а не адаптируется ослаблением assertions.

Очистка выполняется в порядке зависимостей: Kafka inbox/result artifacts,
`bind_partner_process`, `eom_events`, registry/DBO/profile test rows.

## Проверка

Минимальные команды:

- `pytest --collect-only -q tests/kafka/test_eom_auto_bind.py`
- `pytest tests/kafka/test_eom_auto_bind.py -v`
- `ruff check tests/kafka/test_eom_auto_bind.py`
- `ruff format tests/kafka/test_eom_auto_bind.py --check`
- `mypy tests/kafka/test_eom_auto_bind.py`

После исправлений повторяется targeted pytest, затем ближайшая Kafka-регрессия.
Финальный review проверяет diff, traceability, тестовые данные, naming, отсутствие
Jira key в тестовой таксономии, секретов и лишних артефактов.

## Критерий завершения

Все строки ledger должны получить подтверждённый результат теста либо явную
классификацию ограничения; document debt отражается как остаточный риск.
