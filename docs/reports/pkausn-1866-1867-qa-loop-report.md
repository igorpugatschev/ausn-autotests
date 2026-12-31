# QA loop: PKAUSN-1866 и PKAUSN-1867

Дата проверки: 2026-07-14. Режим: `regression-audit` с утверждённым follow-up `maintenance/post-fix-retest`, contract-first, Kafka consumer.

## Источники контракта

- Jira PKAUSN-1866 и PKAUSN-1867: полные описания и acceptance criteria.
- `categorizer.rules` тестового контура: семь правил PKAUSN-1866 существуют, включены и содержат `foreignComputation`.
- `C:\work\ausn\ausn-categorizer\src\main\resources\liquibase\rules\`: Liquibase-описания правил.
- `C:\work\ausn\ausn-categorizer\src\test\kotlin\`: продуктовые контрактные тесты для прямого переноса, разделения суммы, guard-условий и округления.
- Коммиты продукта: PKAUSN-1866 — `0c408ad`, PKAUSN-1867 — `af61e9f`.

## Ledger покрытия

| id | scope | feature | source | source_confidence | user_story | expected_behavior | scenario_type | test_data | current_coverage | status | defect_class | fix | verification | risk | owner_next_step |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QL-001 | PKAUSN-1866 / 7 правил | Прямой перенос валютной суммы | Jira + Liquibase + БД правил | primary | Как потребитель результата категоризации, я получаю валютную сумму в разметке | Для каждого из семи правил `foreignCurrencyAmount` переносится без вычисления; правило, налоговая база и сумма не меняются | regression | Операция создаётся тестом с уникальными идентификаторами | covered | RETESTED_PASS | none | Добавлен параметризованный Kafka-тест семи правил | `pytest ...test_foreign_currency_markup.py`: 22 passed | Зависимость от доступности Kafka и БД стенда | human |
| QL-002 | PKAUSN-1866 / 7 правил | Обработка отсутствующей валютной суммы | Jira + продуктовые тесты | primary | Как потребитель, я могу обработать рублёвую или неполную валютную операцию | При входном `foreignCurrencyAmount=null` выходное значение остаётся `null`, ошибок нет | negative | Те же динамические операции, поле задаётся `None` | covered | RETESTED_PASS | none | Добавлены семь null-сценариев | `pytest ...test_foreign_currency_markup.py`: 22 passed | Зависимость от стенда | human |
| QL-003 | PKAUSN-1867 / ACQUIRING_INCOMING_4_4_1_FNS | Валютная сумма всех частей эквайринга | Jira + Liquibase + продуктовые тесты | primary | Как потребитель, я получаю валютный эквивалент дохода, комиссии и возврата | Для трёх частей значения равны `taxBaseAmount / exchangeRate`: 100.00, 5.00, 5.00 | positive | Операция эквайринга создаётся тестом | covered | RETESTED_PASS | none | Добавлен сквозной Kafka-тест всех частей | `pytest ...test_foreign_currency_markup.py`: 22 passed | Зависимость от текста назначения платежа на стенде | human |
| QL-004 | PKAUSN-1867 / guard-условия | Ограничения валютного вычисления | Jira + продуктовые тесты | primary | Как потребитель, я не получаю ложную валютную сумму | При RUB, пустом, нулевом или отрицательном курсе валютные суммы остаются `null` | boundary | Четыре уникальные операции создаются тестом | covered | RETESTED_PASS | none | Добавлены четыре guard-сценария | `pytest ...test_foreign_currency_markup.py`: 22 passed | Зависимость от стенда | human |
| QL-005 | PKAUSN-1867 / один markup item | Ограничение по числу частей | Jira + продуктовые тесты | primary | Как потребитель, я не получаю вычисление для неразделённой операции | При одном элементе разметки валютная сумма не вычисляется | boundary | Операция без комиссии и возврата создаётся тестом | covered | RETESTED_PASS | none | Добавлен сценарий одного элемента | `pytest ...test_foreign_currency_markup.py`: 22 passed | Зависимость от правил стенда | human |
| QL-006 | PKAUSN-1867 / округление | HALF_UP, scale 2 | Jira + продуктовые тесты | primary | Как потребитель, я получаю денежное округление по контракту | 10/8 = 1.25, 1/8 = 0.13 для комиссии и возврата | boundary | Операция с курсом 8 создаётся тестом | covered | RETESTED_PASS | none | Добавлен сценарий точного округления | `pytest ...test_foreign_currency_markup.py`: 22 passed | Представление чисел нормализуется через Decimal | human |
| QL-006A | PKAUSN-1867 / два markup item | Нижняя граница числа частей | Jira + реализация enricher | primary | Как потребитель, я получаю расчёт уже для двух частей | При ровно двух элементах обе валютные суммы вычисляются | boundary | Операция с доходом и комиссией создаётся тестом | covered | RETESTED_PASS | none | Добавлен сценарий нижней границы | `pytest ...test_foreign_currency_markup.py`: 22 passed | Зависимость от стенда | human |
| QL-007 | QA Kafka client | Чтение валютной суммы из core DB | Схема результата + код клиента | primary | Как тест, я сверяю фактическую валютную разметку независимо от источника результата | Нормализация core DB сохраняет `foreignCurrencyAmount` | regression | Изолированный unit payload | covered | RETESTED_PASS | test_bug | Общая нормализация применена и для core DB | `pytest tests/unit/test_kafka_categorizer_client.py`: pass | Изменён общий клиент — обязателен review | human |
| QL-008 | QA model | Сериализация курса валюты | Jira input contract + модель продукта | primary | Как Kafka-тест, я отправляю курс валюты по контракту | `exchangeRate` присутствует в сериализованном `OperationBody` | regression | Изолированная Pydantic-модель | covered | RETESTED_PASS | test_bug | В модель добавлено опциональное поле `exchangeRate` | `pytest tests/unit/test_categorizer_models.py`: pass | Изменена общая модель — обязателен review | human |
| QL-009 | Legacy Hlynov RUB fixtures | Существующая регрессия правила Hlynov | Liquibase + `ausn-core` input validator + Graylog + стенд | primary | Как QA, я сохраняю работоспособность старых RUB-сценариев | Два положительных JSON-сценария должны категоризироваться правилом Hlynov и содержать только одну из операционных дат | regression | Статические JSON-файлы с уникальными runtime IDs | covered | RETESTED_PASS | test_data_issue | Из P1/P2 удалена входящая `chargeDate`, сохранена исходящая `drawDate` | До исправления: P1/P2 timeout; после исправления: `5 passed in 20.25s` | Нет; доступность Kafka/БД остаётся общей стендовой зависимостью | human |

## Triage legacy Hlynov

- Оба payload успешно категоризировались самим categorizer и получили правило Hlynov, но не сохранялись в `ausn-core.operations`.
- В `front-module.operations` и `categorized_buffer_operation` они оставались в `IN_PROGRESS`.
- Коррелированные Graylog-события подтвердили `IllegalArgumentException` из `OperationsService.validateMessage`: одновременно переданы `drawDate` и `chargeDate`.
- Контракт `ausn-core` требует ровно одну из этих дат. Для исходящих операций оставлена `drawDate`; изменение значения дат без удаления одного поля ожидаемо не решало проблему.
- После однофакторной правки оба позитивных сценария и весь legacy-набор прошли.

## Quality gate

- 22 Kafka-сценария после финального retest: `22 passed in 18.60s` в четырёх параллельных worker-процессах.
- Legacy Hlynov: `5 passed in 20.25s`.
- 41 unit-тест: `41 passed in 0.41s`.
- Collect-only: 27 Kafka-сценариев собрано.
- Ruff check и format check: успешно.
- mypy: ошибок в пяти изменённых Python-файлах нет.
- Human review общего Kafka-клиента и модели: `approve`, блокирующих findings нет.

## Итог

Контракт обеих задач покрыт 22 динамическими Kafka-сценариями. Исправлены две блокирующие ошибки QA-инфраструктуры: отсутствие `exchangeRate` во входной модели и потеря `foreignCurrencyAmount` при чтении результата из core DB. Дополнительно актуализированы два legacy Hlynov payload, нарушавшие входной контракт дат `ausn-core`. Внешние записи, Jira worklog, комментарии, merge и push не выполнялись.
