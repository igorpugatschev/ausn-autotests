# Отчёт QA loop: PKAUSN-1877

Дата: 2026-07-15

Режим: `$ausn-qa-loop`, `single-task`

Ветка: `codex/pkausn-1877-currency-exchange`

Неизменяемый диапазон реализации и независимого review: `c4cda4b..3c6b804`. Текущий `HEAD` намеренно не используется как граница диапазона.

## Результат

- Статус: `DONE`.
- Добавлено Kafka-покрытие семи позитивных вариантов валютного обмена: legacy INCOMING/OUTGOING, три литерала безналичной инвалюты и две комбинации конвертации с основанием.
- Добавлено семь negative guards: разные ИНН для каждой из трёх ветвей и отсутствие каждой половины двух новых AND-условий.
- Для каждого позитивного варианта подтверждены точное правило, единственный markup, `taxBaseCode=5`, `taxBaseAmount=amount` и `foreignCurrencyAmount`, включая `None`.
- Независимый review: `APPROVED`, замечаний нет.
- Product code, Postman, общий Kafka client и `C:\work\ausn` не изменялись. Merge, push и внешние записи не выполнялись.

## Источники контракта

- Jira `PKAUSN-1877`: сохраняются направления INCOMING/OUTGOING, обязательные ненулевые payer, recipient, их ИНН и paymentPurpose, а также равенство ИНН. Сохраняется legacy-ветвь `исполнена заявка` + `клиента` + `по курсу`.
- Jira добавляет ветвь действия `зачисление` или `списание` вместе с одним из литералов `безнал.инвал.`, `безналичной инвалюты`, `безнал инвалюты`.
- Jira добавляет ветвь `операция конвертации` или `конвертация` вместе с `согл. поручения` или `согл. распоряжения`.
- GitLab MR `!253`: content commit `c7408ad`, merge commit `02891e6`.
- Liquibase: `C:\work\ausn\ausn-categorizer\src\main\resources\liquibase\rules\rule-4.15.1-currency_exchange_incoming_outgoing_non_taxable.xml`; правило `CURRENCY_EXCHANGE_INCOMING_OUTGOING_NON_TAXABLE_4_15_1`, priority `2`, `taxBaseCode=5`, computation `amount`, foreign computation `foreignCurrencyAmount`.
- Стендовая БД `categorizer.rules`: правило найдено включённым; condition и вычисления совпадают с Jira и Liquibase для проверяемого scope.
- Актуализация исходников, SocratiCode preflight и остановка watcher выполнены до цикла. Expected behavior взят из Jira, immutable GitLab commits и Liquibase/DB, а не из существующего pytest.
- Вторичные документы `docs/categorize-rules/CURRENCY_EXCHANGE_INCOMING_OUTGOING_NON_TAXABLE_4_15_1.md`, `docs/reports/categorizer-rules-fix-report.md` и `docs/categorizer-wiki/FNS_METHODOLOGY_SECTIONS.md` перечисляют только legacy-ветвь. Они не использовались как источник expected behavior и в этой задаче не изменялись.

## Изменения

- `pytest.ini`: зарегистрирован marker `pkausn_1877`.
- `tests/kafka/categorizer/test_currency_exchange_incoming_outgoing_non_taxable_4_15_1.py`: добавлены матрицы 7 positive и 7 negative сценариев, загрузка синтетического сообщения и точные assertions результата.
- `tests/data/categorizer/CURRENCY_EXCHANGE_INCOMING_OUTGOING_NON_TAXABLE_4_15_1/P3_PKAUSN_1877_EXTENDED.json`: добавлено минимальное синтетическое Kafka-сообщение с ненулевыми payer, recipient, ИНН и paymentPurpose.
- `docs/reports/pkausn-1877-qa-loop-report.md`: добавлен настоящий ledger и evidence цикла.

## Тестовые данные

- Тип: синтетический Kafka event без банковских payload и персональных данных из Jira.
- Базовые условия: INCOMING, одинаковые ИНН payer/recipient, amount `10000.0`, foreignCurrencyAmount `123.45`; параметризация меняет направление, paymentPurpose и foreignCurrencyAmount.
- Legacy INCOMING отдельно проверяет `foreignCurrencyAmount=None`; остальные позитивные варианты используют `123.45`.
- Negative guards меняют только проверяемую часть: ИНН recipient либо одну половину нового AND-условия.
- `KafkaCategorizerClient` назначает уникальные идентификаторы корреляции при каждом запуске; ожидание ответа ограничено timeout `30.0` секунд. Общий client не менялся.
- Cleanup consumer-flow не предусмотрен. Остаточная зависимость от Kafka/Redpanda и consumer отражена в ledger.

## Loop ledger

| id | scope | feature | source | source_confidence | user_story | expected_behavior | scenario_type | test_data | current_coverage | status | defect_class | fix | verification | risk | owner_next_step |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QL-1877-01 | PKAUSN-1877 / legacy INCOMING | Валютный обмен по заявке клиента | Jira PKAUSN-1877; MR !253; Liquibase 4.15.1; enabled `categorizer.rules` | primary | Входящий обмен между своими счетами по legacy-маркерам должен сохраниться | При одинаковых ИНН и всех legacy-маркерах применяется target rule; единственный markup равен code 5, amount `10000.0`, foreign `None` | regression | P3; INCOMING; `Исполнена заявка клиента по курсу 85.50`; foreign `None` | covered | RETESTED_PASS | none | Добавлен case `legacy-incoming` с точными assertions | `pytest -m pkausn_1877 -v`: case `legacy-incoming` вошёл в `14 passed`; module `17 passed` | Доступность Kafka/consumer | qa |
| QL-1877-02 | PKAUSN-1877 / legacy OUTGOING | Валютный обмен по заявке клиента | Jira PKAUSN-1877; MR !253; Liquibase 4.15.1; enabled `categorizer.rules` | primary | Исходящий обмен и регистронезависимость legacy-маркеров должны сохраниться | При одинаковых ИНН применяется target rule; единственный markup равен code 5, amount `10000.0`, foreign `123.45` | regression | P3; OUTGOING; uppercase legacy purpose; foreign `123.45` | covered | RETESTED_PASS | none | Добавлен case `legacy-outgoing` с точными assertions | `pytest -m pkausn_1877 -v`: case `legacy-outgoing` вошёл в `14 passed`; module `17 passed` | Доступность Kafka/consumer | qa |
| QL-1877-03 | PKAUSN-1877 / action and currency | Литерал `безнал.инвал.` | Jira PKAUSN-1877; MR !253; Liquibase 4.15.1; DB condition | primary | Зачисление с сокращённым литералом инвалюты должно категоризироваться | `зачисление` вместе с `безнал.инвал.` применяет target rule; exact code 5, amount и foreign | positive | P3; INCOMING; case `cashless-dot` | covered | RETESTED_PASS | none | Добавлен отдельный variant новой ветви | `pytest -m pkausn_1877 -v`: `cashless-dot` вошёл в `14 passed`; module `17 passed` | Доступность Kafka/consumer | qa |
| QL-1877-04 | PKAUSN-1877 / action and currency | Литерал `безналичной инвалюты` | Jira PKAUSN-1877; MR !253; Liquibase 4.15.1; DB condition | primary | Списание с полной формой инвалюты должно категоризироваться | `списание` вместе с `безналичной инвалюты` применяет target rule; exact code 5, amount и foreign | positive | P3; OUTGOING; case `cashless-full` | covered | RETESTED_PASS | none | Добавлен отдельный variant новой ветви | `pytest -m pkausn_1877 -v`: `cashless-full` вошёл в `14 passed`; module `17 passed` | Доступность Kafka/consumer | qa |
| QL-1877-05 | PKAUSN-1877 / action and currency | Литерал `безнал инвалюты` и mixed case | Jira PKAUSN-1877; MR !253; Liquibase `containsAnyIgnoreCase`; DB condition | primary | Литерал без точки должен работать без учёта регистра | Mixed-case `зачисление` вместе с `безнал инвалюты` применяет target rule; exact code 5, amount и foreign | boundary | P3; INCOMING; case `cashless-no-dot-mixed-case` | covered | RETESTED_PASS | none | Добавлен отдельный mixed-case variant | `pytest -m pkausn_1877 -v`: `cashless-no-dot-mixed-case` вошёл в `14 passed`; module `17 passed` | Доступность Kafka/consumer | qa |
| QL-1877-06 | PKAUSN-1877 / conversion and agreement | Операция конвертации по поручению | Jira PKAUSN-1877; MR !253; Liquibase 4.15.1; DB condition | primary | Операция конвертации по поручению должна категоризироваться | `операция конвертации` вместе с `согл. поручения` применяет target rule; exact code 5, amount и foreign | positive | P3; INCOMING; case `conversion-operation-order` | covered | RETESTED_PASS | none | Добавлен отдельный variant новой ветви | `pytest -m pkausn_1877 -v`: `conversion-operation-order` вошёл в `14 passed`; module `17 passed` | Доступность Kafka/consumer | qa |
| QL-1877-07 | PKAUSN-1877 / conversion and agreement | Конвертация по распоряжению | Jira PKAUSN-1877; MR !253; Liquibase 4.15.1; DB condition | primary | Исходящая конвертация по распоряжению должна категоризироваться | `конвертация` вместе с `согл. распоряжения` применяет target rule; exact code 5, amount и foreign | positive | P3; OUTGOING; case `conversion-disposal-outgoing` | covered | RETESTED_PASS | none | Добавлен отдельный variant новой ветви | `pytest -m pkausn_1877 -v`: `conversion-disposal-outgoing` вошёл в `14 passed`; module `17 passed` | Доступность Kafka/consumer | qa |
| QL-1877-08 | PKAUSN-1877 / same-INN guard | Равенство ИНН во всех ветвях | Jira PKAUSN-1877; MR !253; Liquibase `payer.inn == recipient.inn`; DB condition | primary | Обмен между разными владельцами не должен попасть в правило своих счетов | При разных ИНН target rule не применяется для legacy, cashless и conversion ветвей | negative | P3; recipient INN изменён; cases `legacy-different-inn`, `cashless-different-inn`, `conversion-different-inn` | covered | RETESTED_PASS | none | Добавлены три guards с проверкой неприменения target | `pytest -m pkausn_1877 -v`: все три different-INN cases вошли в `14 passed`; module `17 passed` | Возможен иной корректный fallback; он не фиксируется | qa |
| QL-1877-09 | PKAUSN-1877 / action and currency | Обязательность действия | Jira PKAUSN-1877; MR !253; Liquibase AND condition | primary | Литерал валюты без зачисления или списания недостаточен | `безналичной инвалюты` без action не применяет target rule | negative | P3; case `currency-without-action` | covered | RETESTED_PASS | none | Добавлен guard отсутствующего действия | `pytest -m pkausn_1877 -v`: `currency-without-action` вошёл в `14 passed`; module `17 passed` | Возможен иной корректный fallback | qa |
| QL-1877-10 | PKAUSN-1877 / action and currency | Обязательность литерала валюты | Jira PKAUSN-1877; MR !253; Liquibase AND condition | primary | Зачисление без литерала инвалюты недостаточно | Action без cashless-currency marker не применяет target rule | negative | P3; case `action-without-currency` | covered | RETESTED_PASS | none | Добавлен guard отсутствующего currency marker | `pytest -m pkausn_1877 -v`: `action-without-currency` вошёл в `14 passed`; module `17 passed` | Возможен иной корректный fallback | qa |
| QL-1877-11 | PKAUSN-1877 / conversion and agreement | Обязательность конвертации | Jira PKAUSN-1877; MR !253; Liquibase AND condition | primary | Основание без маркера обмена недостаточно | `согл. поручения` без conversion marker не применяет target rule | negative | P3; case `agreement-without-conversion` | covered | RETESTED_PASS | none | Добавлен guard отсутствующей конвертации | `pytest -m pkausn_1877 -v`: `agreement-without-conversion` вошёл в `14 passed`; module `17 passed` | Возможен иной корректный fallback | qa |
| QL-1877-12 | PKAUSN-1877 / conversion and agreement | Обязательность основания | Jira PKAUSN-1877; MR !253; Liquibase AND condition | primary | Конвертация без поручения или распоряжения недостаточна | Conversion marker без agreement marker не применяет target rule | negative | P3; case `conversion-without-agreement` | covered | RETESTED_PASS | none | Добавлен guard отсутствующего основания | `pytest -m pkausn_1877 -v`: `conversion-without-agreement` вошёл в `14 passed`; module `17 passed` | Возможен иной корректный fallback | qa |
| QL-1877-13 | PKAUSN-1877 / markup | Точные значения разметки | Jira PKAUSN-1877; MR !253; Liquibase computation; enabled `categorizer.rules` | primary | Каждая применившаяся ветвь должна вернуть полную и точную разметку необлагаемой базы | Ровно один item: code 5; taxBaseAmount равен amount; foreignCurrencyAmount равен входному значению, включая `None` | regression | Все 7 positive cases; amount `10000.0`; foreign `None` или `123.45` | covered | RETESTED_PASS | none | Добавлен общий строгий helper assertion без ослабления контракта | `pytest -m pkausn_1877 -v`: `14 passed`; свежий module retest `17 passed in 71.28s` | Decimal сравнивается через строковое представление входа и результата | qa |
| QL-1877-14 | PKAUSN-1877 / Kafka correlation | Асинхронная корреляция | QA client `src/clients/kafka.py`; успешные marker и module runs | secondary | Каждый сценарий должен проверить ответ именно на своё сообщение | Уникальные IDs связывают request и response; ожидание bounded; business assertions выполняются после correlation | async | P3; уникальные IDs назначаются client; timeout `30.0` | covered | RETESTED_PASS | none | Общий client не менялся; существующий механизм переиспользован | Marker `14 passed`; полный модуль `17 passed`; каждый scenario получил found-result | Нет явного cleanup; доступность Kafka/consumer влияет на прогон | qa |
| QL-1877-15 | PKAUSN-1877 / secondary docs | Актуальность описания правила | Primary Jira/MR/Liquibase/DB; устаревшие QA docs | secondary | Справочные документы должны отражать все три ветви правила | Secondary docs должны быть синхронизированы с уже принятым primary contract | regression | Read-only сопоставление трёх secondary документов с Liquibase condition | obsolete | DONE_WITH_CONCERNS | unknown | Документы не менялись: это residual risk вне ownership реализации теста | `rg` по secondary docs: описана только legacy-ветвь; Liquibase содержит legacy, cashless и conversion | Читатель старых документов может пропустить новые contract branches | qa |

## TDD и проверки

### Baseline

- Полный currency-exchange модуль до изменений: `3 passed in 17.96s`.

### RED

- Marker `pkausn_1877` после добавления семи positive cases, но до fixture: `7 failed, 1828 deselected in 7.37s`.
- Все семь падений имели ожидаемую причину `FileNotFoundError: P3_PKAUSN_1877_EXTENDED.json`; ошибок импорта и collection не было. Это запланированный TDD RED, а не дефект продукта.

### GREEN и post-fix retest

- Marker после добавления fixture и семи guards: `14 passed, 1828 deselected in 31.66s`.
- Первый полный retest модуля: `17 passed in 39.60s`.
- Свежий полный retest после финального уточнения только module docstring: `17 passed in 71.28s`. Исполняемый код между этими двумя прогонами не менялся.
- Один sandbox-run без сетевого доступа завершился `17 skipped` по штатной причине недоступности Redpanda Console API; после него выполнен успешный elevated retest `17 passed in 71.28s`. Это средовое ограничение, не flaky бизнес-результата.
- `ruff check --no-cache tests/kafka/categorizer/test_currency_exchange_incoming_outgoing_non_taxable_4_15_1.py`: `All checks passed!`.
- `ruff format --no-cache tests/kafka/categorizer/test_currency_exchange_incoming_outgoing_non_taxable_4_15_1.py --check`: `1 file already formatted`.
- `mypy tests/kafka/categorizer/test_currency_exchange_incoming_outgoing_non_taxable_4_15_1.py`: `Success: no issues found in 1 source file`.
- `pytest -p no:cacheprovider --collect-only -m pkausn_1877 -q`: ровно `14 selected`.
- `git diff --check` и `git diff --cached --check`: без ошибок.
- Проверка task scope: три implementation-файла, `189 insertions`, `2 deletions`; Postman и общий Kafka client не изменялись.
- Поиск секретов по трём implementation-артефактам: совпадений нет.

Тесты в docs-only Task 2 повторно не запускались: этот отчёт не меняет исполняемый код. Для документа выполняются UTF-8, schema, diff, scope и secret checks.

## Независимый review

- Неизменяемый implementation range `c4cda4b..3c6b804` проверен независимо.
- Verdict: `APPROVED`; замечаний Critical, Important и Minor нет.
- Подтверждены соответствие primary contract, трассировка 7 positive и 7 negative сценариев, строгие markup assertions, изоляция синтетических данных и ограниченный diff.

## Риски и ручные решения

- Secondary rules docs перечисляют только legacy-ветвь и отстают от Jira/MR/Liquibase/DB. Они намеренно не обновлялись в этом scope; риск не влияет на доказанное runtime-поведение, но требует отдельной синхронизации документации.
- Negative guards проверяют только неприменение target rule. Конкретный fallback не закреплён, поскольку для него нет primary contract в scope PKAUSN-1877.
- Kafka/Redpanda и consumer остаются внешней зависимостью асинхронного прогона; timeout ограничивает ожидание, но не устраняет средовой риск.
- Postman не менялся: pytest является первичным QA-покрытием Kafka/categorizer для этого контракта.

## Текст для журнала времени

Проведён contract-first QA loop по PKAUSN-1877: сопоставлены Jira, GitLab MR !253 (content `c7408ad`, merge `02891e6`), Liquibase-правило 4.15.1 и включённая запись `categorizer.rules`. Реализованы и проверены 7 positive сценариев: legacy INCOMING/OUTGOING, все три литерала безналичной инвалюты и обе комбинации конвертации с основанием; добавлены 7 negative guards для разных ИНН и отсутствия каждой половины новых AND-условий. Для каждого позитивного сценария подтверждены target rule, единственный markup, `taxBaseCode=5`, точный `taxBaseAmount=amount` и `foreignCurrencyAmount`, включая `None`. Выполнены baseline (`3 passed`), TDD RED (`7 FileNotFoundError`), GREEN marker (`14 passed`), полный post-fix retest (`17 passed`), Ruff, format-check, mypy, collect-only, diff/scope/secret gates. Независимый review завершён `APPROVED` без замечаний. Устаревшие secondary rules docs отмечены как residual risk и не изменялись; merge, push и внешние записи не выполнялись.
