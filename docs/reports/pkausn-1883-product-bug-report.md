# Баг-репорт: правило 4.4.1 не выделяет комиссию из фразы «За вычетом комиссии»

## Summary

В `ausn-categorizer` правило `ACQUIRING_INCOMING_4_4_1_FNS` выбирается для полной формы `расчеты по договору`, но не выделяет сумму из фразы `За вычетом комиссии 1614.08` в отдельный `taxBaseCode=3`.

Связанная задача: `PKAUSN-1883`.

## Expected

Для входящей операции со счётом плательщика `30232...` и назначением
`Расчеты по договору Э-1822-У. За вычетом комиссии 1614.08, в т.ч. НДС 22%`:

- применяется `ACQUIRING_INCOMING_4_4_1_FNS`;
- `markupItems` содержит расходную комиссию `taxBaseCode=3`, `taxBaseAmount=1614.08`;
- `markupItems` содержит восстановленную налоговую базу `taxBaseCode=5`, `taxBaseAmount=63001.00`;
- элемент с `taxBaseCode=1` отсутствует.

Расчёт: `61386.92 + 1614.08 = 63001.00`.

Источники контракта:

- Jira `PKAUSN-1883`;
- GitLab MR `!254`, content commit `28caabe41f2ed6fde57340f36bbca3c32dfbd877`, merge commit `e1d3a107168f1345545ac4dbe87311629a347203`;
- Liquibase `rule-4.4.1-acquiring_incoming_fns.xml`;
- включённая запись `categorizer.rules` для `ACQUIRING_INCOMING_4_4_1_FNS`.

## Actual

Правило выбирается корректно, но результат содержит только:

```text
ruleName = ACQUIRING_INCOMING_4_4_1_FNS
markupItems = [{taxBaseCode: 5, taxBaseAmount: 61386.92}]
```

Комиссия `taxBaseCode=3 / 1614.08` отсутствует, а `taxBaseCode=5` остаётся равным исходной сумме `61386.92` вместо `63001.00`.

Результат воспроизведён три раза из трёх: в marker-прогоне implementer, в изолированном повторе implementer и в независимом изолированном повторе reviewer.

## Test data

- Тип данных: синтетическое Kafka event data, без payload и персональных данных из Jira.
- Направление: `INCOMING`.
- Счёт плательщика: префикс `30232`.
- Сумма операции: `61386.92` RUB.
- Комиссия в назначении: `1614.08` RUB.
- Назначение: `Расчеты по договору Э-1822-У. За вычетом комиссии 1614.08, в т.ч. НДС 22%`.
- Идентификаторы: уникальные `id`, `traceId`, `operationIdempotencyKey` и `operationDocId` назначаются Kafka-клиентом на каждом запуске.
- Cleanup/idempotency: отдельный cleanup не требуется; результаты различаются по уникальным correlation identifiers.

Диагностический fixture `P7_PKAUSN_1883_DOGOVORU.json` и строгий pytest-reproducer сохранены в изолированном blocked-worktree и намеренно не включены в acceptance-ready ветку до исправления продукта.

## Endpoint/topic/table

- Endpoint: не применимо.
- Input topic: `operation-categorizer.operation-in`.
- Result source: таблица результатов категоризации, читаемая `KafkaCategorizerClient` по correlation identifiers.
- Contract table: `categorizer.rules`.
- Component/service: `ausn-categorizer`.
- Rule: `ACQUIRING_INCOMING_4_4_1_FNS` (`4.4.1`).

## Logs/evidence

- Marker-прогон: `1 failed, 3 passed`; exact full-form case вернул только `code5=61386.92`.
- Изолированный повтор implementer: `1 failed in 7.76s`, тот же actual.
- Независимый изолированный повтор reviewer: `1 failed in 6.97s`, тот же actual.
- Product Kotlin test для exact-фразы проверяет выбор правила, наличие code 5 и отсутствие code 1, но не проверяет code 3 и точные суммы.
- Соседний Kotlin test с литералом `Комиссия 1614.08` проверяет полный split `code3=1614.08` и `code5=63001.00`.
- Полный QA-loop evidence: `docs/reports/pkausn-1883-qa-loop-report.md`.

## Reproduction command

В изолированном blocked-worktree PKAUSN-1883, без `-n`:

```powershell
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m dotenv -f C:\Users\qa\PycharmProjects\ausn-qa-project\.env run -- C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest -m pkausn_1883 -v
```

## Steps to reproduce

1. Отправить синтетическую входящую операцию с суммой `61386.92`, payer account `30232...` и указанным назначением в `operation-categorizer.operation-in`.
2. Дождаться результата категоризации по уникальным correlation identifiers.
3. Проверить, что выбрано правило `ACQUIRING_INCOMING_4_4_1_FNS`.
4. Сравнить фактический набор `markupItems` с ожидаемыми парами `3/1614.08` и `5/63001.00`.

## Affected tests

- `tests/kafka/categorizer/test_acquiring_incoming_4_4_1_fns.py::test_acquiring_contract_marker_pkausn_1883[full-dogovoru]` — `failed`, сохранён в blocked-worktree.
- Остальные диагностические PKAUSN-1883 cases (`legacy-dog-dot`, `mixed-case`, отсутствие `комис`) — `passed` в marker-прогоне, но не включены в acceptance-ready ветку до снятия product blocker.

## Impact

- Комиссия банка не попадает в расходную разметку `taxBaseCode=3`.
- Восстановленная налоговая база `taxBaseCode=5` занижается на `1614.08`.
- Операции с полной Jira-формулировкой могут формировать некорректную налоговую разметку при внешне успешном выборе правила.
- Существующий product regression test не обнаруживает дефект, поскольку не утверждает точную комиссию для этой фразы.

## Verification status

- Статус: confirmed by test.
- Частота: `3/3` воспроизведений.
- Классификация: `product_bug`, высокая уверенность.
- Требуется: доработать extraction commission для формы `комиссии` / фразы `за вычетом комиссии`, добавить точные Kotlin assertions, затем выполнить строгий pytest post-fix retest.

## Поля для ручной регистрации в Jira

- Тип: `Bug`.
- Приоритет: `Medium` — соответствует приоритету связанной задачи, если triage команды не определит более высокий.
- Компонент: `АУСН-адаптер :: Категоризатор`.
- Fix Version: `1.9.0` — как в `PKAUSN-1883`, если версия остаётся актуальной на момент создания.
- Связь: `relates to PKAUSN-1883` (`Relates`).

Автоматическая запись в Jira не выполняется: корпоративный Atlassian MCP используется только в read-only режиме.
