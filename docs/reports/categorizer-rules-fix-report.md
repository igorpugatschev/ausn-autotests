# Отчет по контракту high-risk правил categorizer

Дата: 2026-06-24

## Цель

Зафиксировать контракт high-risk правил categorizer перед исправлением QA fixtures и harness. Categorizer работает как Kafka consumer, поэтому контракт проверяется не через REST API, а через правила категоризации, данные БД и product-тесты сервиса `ausn-categorizer`.

## Источники контракта

- БД `categorizer.rules`: актуальные условия и приоритеты high-risk правил проверены через `test_pgdb`.
- Product-тесты `C:\work\ausn\ausn-categorizer`:
  - `RuleSelfPayoutTest.kt` подтверждает, что `SELF_PAYOUT` должен срабатывать для самоперевода.
  - `Rule4131DepositTransferIncomingOutgoingNonTaxableTest.kt` подтверждает overlap-контракт: при одновременном выполнении условий `SELF_PAYOUT` и `DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1` побеждает `SELF_PAYOUT`.
  - `categorized_operation.dividends_outgoing_4_19_1.json` и `rule-4.19.1-dividends_outgoing.xml` подтверждают expected markup для `DIVIDENDS_OUTGOING_4_19_1`.
- Локальный QA worktree `C:\tmp\ausn-qa-project-categorizer-rules` использован для фиксации baseline и последующих исправлений fixtures.
- Локальные экспортированные docs/CSV не являются источником истины при расхождении с БД `categorizer.rules` и актуальными product-тестами.

## Query snapshot

Проверено через `test_pgdb` 2026-06-24.

SQL-запрос без секретов:

```sql
SELECT name, data->>'priority' AS priority, data->>'condition' AS condition
FROM rules
WHERE enabled IS TRUE
  AND name IN (
    'SELF_PAYOUT',
    'DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1',
    'DIVIDENDS_OUTGOING_4_19_1',
    'CURRENCY_EXCHANGE_INCOMING_OUTGOING_NON_TAXABLE_4_15_1',
    'BANK_COMMISSION_CASH_WITHDRAWAL_4_7_1_HLYNOV'
  )
ORDER BY (data->>'priority')::int, name;
```

Нормализованный фрагмент результата `categorizer.rules.data`:

| Rule | Priority | Direction | Ключевые условия | Expected markup | Источник |
| --- | ---: | --- | --- | --- | --- |
| `SELF_PAYOUT` | 2 | `INCOMING` или `OUTGOING` | payer/recipient совпадают по ИНН или имени; purpose содержит markers собственного перевода; purpose не содержит `возврат` и `оплата` | `taxBaseCode=5`; `computation=amount`; `foreignComputation=foreignCurrencyAmount` | `categorizer.rules`; `RuleSelfPayoutTest.kt`; `rule-self_payout.xml` |
| `CURRENCY_EXCHANGE_INCOMING_OUTGOING_NON_TAXABLE_4_15_1` | 2 | `INCOMING` или `OUTGOING` | `payer.inn == recipient.inn`; purpose содержит `исполнена заявка`, `клиента`, `по курсу` | `taxBaseCode=5`; `computation=amount`; `foreignComputation=foreignCurrencyAmount` | `categorizer.rules`; `rule-4.15.1-currency_exchange_incoming_outgoing_non_taxable.xml` |
| `BANK_COMMISSION_CASH_WITHDRAWAL_4_7_1_HLYNOV` | 3 | `OUTGOING` | `recipient.account` начинается с `30232`; purpose содержит marker комиссии за снятие наличных в нашем или чужом банкомате | `taxBaseCode=3`; `computation=amount`; `foreignComputation` не зафиксировано в этом QA-отчёте | `categorizer.rules`; `rule-4.7.1-bank_commission_cash_withdrawal_hlynov.xml` |
| `DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1` | 3 | `INCOMING` или `OUTGOING` | payer/recipient non-null; `payer.inn`/`recipient.inn` non-null; `payer.account` или `recipient.account` начинается с `421` или `423` | `taxBaseCode=5`; `computation=amount`; `foreignComputation=foreignCurrencyAmount` | `categorizer.rules`; `Rule4131DepositTransferIncomingOutgoingNonTaxableTest.kt`; `rule-4.13.1-deposit_transfer_incoming_outgoing_non_taxable.xml` |
| `DIVIDENDS_OUTGOING_4_19_1` | 9 | `OUTGOING` | purpose содержит `дивиденд`; purpose не содержит markers НДФЛ; `kbk == null`; payer/recipient non-null; `payer.inn == recipient.inn` | `taxBaseCode=5`; `computation=amount`; `foreignComputation=foreignCurrencyAmount` | `categorizer.rules`; `categorized_operation.dividends_outgoing_4_19_1.json`; `rule-4.19.1-dividends_outgoing.xml` |

## Зафиксированные условия правил

### SELF_PAYOUT

- Priority: `2`.
- Direction: `INCOMING` или `OUTGOING`.
- `payer` и `recipient` совпадают по ИНН или имени.
- `paymentPurpose` содержит markers собственного перевода.
- `paymentPurpose` не содержит `возврат` и `оплата`.

### DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1

- Priority: `3`.
- Direction: `INCOMING` или `OUTGOING`.
- `payer` и `recipient` не равны `null`.
- `payer.inn` и `recipient.inn` не равны `null`.
- `payer.account` или `recipient.account` начинается с `421` или `423`.

### DIVIDENDS_OUTGOING_4_19_1

- Priority: `9`.
- Direction: `OUTGOING`.
- `paymentPurpose` содержит `дивиденд` без учета регистра.
- `paymentPurpose` не содержит markers НДФЛ.
- `kbk == null`.
- `payer` и `recipient` не равны `null`.
- `payer.inn == recipient.inn`.

### CURRENCY_EXCHANGE_INCOMING_OUTGOING_NON_TAXABLE_4_15_1

- Priority: `2`.
- Direction: `INCOMING` или `OUTGOING`.
- `payer.inn == recipient.inn`.
- `paymentPurpose` содержит все markers без учета регистра: `исполнена заявка`, `клиента`, `по курсу`.

### BANK_COMMISSION_CASH_WITHDRAWAL_4_7_1_HLYNOV

- Priority: `3`.
- Direction: `OUTGOING`.
- `recipient.account` начинается с `30232`.
- `paymentPurpose` содержит один из markers без учета регистра:
  - `Комиссия за снятие наличных в нашем банкомате`
  - `Комиссия за снятие наличных в чужом банкомате`

## Baseline

- `pytest collect-only`: `972 tests collected`.
- Первый high-risk запуск без `.env` в worktree падал на подключении к БД с ошибкой `fe_sendauth: no password supplied`.
- После копирования игнорируемого `.env` single `SELF_PAYOUT/P1` дошел до БД, но результат категоризации не был найден за 30 секунд.
- Baseline подтверждает, что для надежной проверки high-risk fixtures нужен Task 4 по lookup/harness: текущий запуск способен дойти до БД, но не гарантирует получение результата categorizer в пределах таймаута.

## Вывод по overlap

Overlap между `SELF_PAYOUT` и `DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1` является intentional product-контрактом. Если одновременно выполняются условия самоперевода и депозитного перевода, должен побеждать `SELF_PAYOUT`.

Следствие для QA fixtures: позитивный fixture `DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1/P1` не должен ожидать депозитное правило, если `paymentPurpose = "Перевод между собственными счетами"`, потому что такой purpose активирует `SELF_PAYOUT` и корректно приводит к победе более приоритетного правила.

## План исправлений/проверок

- Обновить high-risk fixtures так, чтобы позитивные кейсы каждого правила не пересекались с более приоритетными правилами, кроме специально помеченных overlap-сценариев.
- Для `DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1/P1` заменить purpose собственного перевода на значение, которое сохраняет депозитный контракт и не активирует `SELF_PAYOUT`.
- Добавить или сохранить отдельную проверку intentional overlap, где оба условия истинны и ожидаемым результатом является `SELF_PAYOUT`.
- В рамках Task 4 доработать lookup/harness для стабильного ожидания результата categorizer после отправки Kafka-события.
- После исправлений повторить:
  - `pytest --collect-only` для контроля набора тестов.
  - Single high-risk запуск по `SELF_PAYOUT/P1`.
  - Targeted high-risk запуск по зафиксированным правилам.

## Выполненные исправления

- Добавлен static gate `tests/static/test_categorizer_json_fixtures.py`: все JSON fixtures из `data/categorizer/**/*.json` валидируются до Kafka-запуска.
- Kafka lookup расширен до всех релевантных идентификаторов операции: `id`, `traceId`, `operationDocId`, `operationIdempotencyKey`; поиск в `ausn-core.operations` сохранен первым.
- Добавлен fallback поиска результата во `front-module.operations` и `front-module.categorized_buffer_operation`, потому что часть проверенных операций создавала записи во front-module раньше, чем они становились доступны в `ausn-core.operations`.
- Для positive-проверок front-module fallback возвращает результат только при наличии непустой разметки; для negative-проверок допускается найденная операция без разметки и без `ruleName`.
- Нормализация front-module `markup_items` поддерживает camelCase/snake_case поля и сохраняет числовые `0` вместо потери falsy-значений.
- `SELF_PAYOUT`: добавлен incoming positive-кейс `P2`, позитивный purpose приведен к контракту самоперевода.
- `DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1`: positive `P1` разведен с `SELF_PAYOUT`, expected-разметка `P1/P2/P3` приведена к контрактному `taxBaseCode=5`, отдельный overlap-кейс `P4` ожидает победу `SELF_PAYOUT`.
- `DIVIDENDS_OUTGOING_4_19_1`: fixture синхронизирован с актуальным правилом `payer.inn == recipient.inn`.
- `BANK_COMMISSION_CASH_WITHDRAWAL_4_7_1_HLYNOV`: добавлены positive/negative Kafka fixtures и pytest-покрытие правила 4.7.1.
- Тесты правил переведены на актуальный корень fixtures `data/categorizer`; ранее часть тестов читала устаревшие дубликаты из `tests/data/categorizer`.

## Делегирование и ревью

- SELF_PAYOUT, депозитные переводы, дивиденды, Хлынов 4.7.1, DATA_ROOT alignment и Kafka/front fallback проверены отдельными ревью-агентами.
- По Kafka/front fallback получено minor-замечание: truthiness-нормализация могла терять `0` в `taxBaseCode`, `categoryCode`, `taxBaseAmount`, `foreignCurrencyAmount`.
- Замечание исправлено: значения выбираются через явную проверку `is not None`, добавлен unit `test_normalize_markup_items_preserves_zero_values`.
- Финальное ревью выявило два важных риска: депозитные positive fixtures ожидали устаревший `taxBaseCode=4`, а overlap `SELF_PAYOUT`/`DEPOSIT_TRANSFER` мог становиться ложноположительным из-за front-module fallback.
- Оба риска обработаны: fixtures `P1/P2/P3` теперь ожидают `taxBaseCode=5`; Kafka client возвращает `source` и `ruleNameSource`; overlap-тест помечает результат как `xfail`, если фактический `ruleName` недоступен и взят только из `expected_rule`.

## Результаты проверок

Локальные проверки после исправлений:

```powershell
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest tests\static\test_categorizer_json_fixtures.py tests\unit\test_kafka_categorizer_client.py -q
# 7 passed

C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest tests\unit\test_kafka_categorizer_client.py -q
# 6 passed

C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m ruff check --no-cache src tests
# All checks passed

C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m ruff format --no-cache src tests --check
# 176 files already formatted

C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m mypy tests\unit\test_kafka_categorizer_client.py tests\static\test_categorizer_json_fixtures.py
# Success: no issues found
```

Сборка targeted-набора:

```powershell
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest --collect-only -q tests\kafka\categorizer\test_self_payout.py tests\kafka\categorizer\test_deposit_transfer_incoming_outgoing_non_taxable_4_13_1.py tests\kafka\categorizer\test_dividends_outgoing_4_19_1.py tests\kafka\categorizer\test_bank_commission_cash_withdrawal_hlynov_4_7_1.py
# 25 tests collected

C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest --collect-only -q tests\kafka\categorizer
# 979 tests collected
```

Live Kafka/DB проверка после финальной правки:

```powershell
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest tests\kafka\categorizer\test_self_payout.py tests\kafka\categorizer\test_deposit_transfer_incoming_outgoing_non_taxable_4_13_1.py tests\kafka\categorizer\test_dividends_outgoing_4_19_1.py tests\kafka\categorizer\test_bank_commission_cash_withdrawal_hlynov_4_7_1.py -q --tb=short
# 24 passed, 1 xfailed in 38.13s
```

## Ограничение front-module fallback

Во `front-module` нет persisted `ruleName`, поэтому fallback заполняет `ruleName` значением `expected_rule` только после того, как `ausn-core.operations` не вернул результат. Kafka client теперь явно возвращает `source` и `ruleNameSource`, чтобы тесты могли отличать authoritative `ausn-core.operations` от диагностического `front-module` fallback.

Для positive-кейсов fallback дополнительно защищен проверкой непустого `markupItems`; для депозитных кейсов pytest сравнивает `taxBaseCode` с expected-разметкой fixture. Overlap `SELF_PAYOUT`/`DEPOSIT_TRANSFER` имеет одинаковую видимую разметку во `front-module` (`taxBaseCode=5`, `categoryCode=None`), поэтому тест не считается доказанным, если `ruleNameSource == "expected_rule"`: такой запуск отмечается `xfail`. Для исследованных high-risk кейсов фактические ruleName дополнительно подтверждались Graylog во время отладки; для новых positive-кейсов рекомендуется всегда проверять expected-разметку и учитывать `ruleNameSource`.
