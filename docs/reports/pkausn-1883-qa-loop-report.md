# Отчёт QA loop: PKAUSN-1883

Дата: 2026-07-15

Режим: `$ausn-qa-loop`, `single-task`

Acceptance-ready ветка отчёта: `codex/pkausn-1883-qa-loop-report`

Неизменяемая база ветки: `e99988d8db2a20e35918f669ebc6e81697f0a613`. Commit самого отчёта в документе заранее не фиксируется; `HEAD` как граница диапазона не используется.

## Результат

- Итоговый статус: `DONE_WITH_CONCERNS`.
- Условие PKAUSN-1883 работает: полная форма `расчеты по договору` применяет `ACQUIRING_INCOMING_4_4_1_FNS`, как и прежняя форма `расчеты по дог.` и mixed-case вариант.
- Для точной Jira-фразы `За вычетом комиссии 1614.08` стенд стабильно вернул только `taxBaseCode=5` на `61386.92`. По контракту требуются отдельная комиссия `taxBaseCode=3` на `1614.08` и восстановленная база `taxBaseCode=5` на `63001.00`.
- Независимый review классифицировал расхождение как `product_bug` с высокой уверенностью. QA assertion не ослаблялся.
- Изменения marker/test/P7 остались незакоммиченными в сохранённом blocked worktree `pkausn-1883` как reproducer и исключены из acceptance-ready цепочки. В текущей ветке добавлен только этот отчёт.
- Combined retest, статические проверки и commit тестового кода не выполнялись по stop-signal после недостигнутого GREEN.
- Продуктовый код, Postman, общие Kafka-клиенты и `C:\work\ausn` не изменялись. Merge, push, Jira/GitLab comment и создание bug ticket не выполнялись.

## Источники контракта

- Jira `PKAUSN-1883`, прочитана 2026-07-15: заменить обязательный маркер `расчеты по дог.` на `расчеты по дог`, сохранив сокращённую форму и добавив полную `договору`; второй обязательный маркер — `комис`. Точный Jira-пример: amount `61386.92`, commission `1614.08`, восстановленная база `63001.00`.
- GitLab MR `!254`: content commit `28caabe41f2ed6fde57340f36bbca3c32dfbd877`, merge commit `e1d3a107168f1345545ac4dbe87311629a347203`.
- Liquibase: `C:\work\ausn\ausn-categorizer\src\main\resources\liquibase\rules\rule-4.4.1-acquiring_incoming_fns.xml` на указанном product commit. Condition содержит `paymentPurpose.containsAllIgnoreCase('расчеты по дог', 'комис')`; priority остаётся `1`; markup задаёт code 5 total income, code 3 commission и code 5 refund.
- Стендовая БД `categorizer.rules`, read-only срез 2026-07-15: правило `ACQUIRING_INCOMING_4_4_1_FNS` включено, condition `расчеты по дог` + `комис` и структура markup совпадают с Liquibase. Отдельного revision ID у DB-среза нет, поэтому неизменяемая версия контракта закреплена content/merge hashes продукта.
- Product Kotlin coverage: `Rule441AcquiringIncomingFnsTest.shouldApplyRule441_WhenPaymentPurposeMatchesRaschetyPoDogovoruWithCommissionDeduction` проверяет применение rule, наличие одного code 5 и отсутствие code 1, но не проверяет code 3 и точные суммы. Соседний тест для литерала `Комиссия 1614.08` утверждает code 3 = `1614.08` и code 5 = `63001.00`.
- Актуализация источников и SocratiCode preflight выполнены до цикла; watcher затронутых индексов остановлен. Expected behavior выведен из Jira, immutable GitLab commits и Liquibase/DB, а не из существующего pytest.

## Анализ расхождения

Точная Jira-фраза проходит condition, потому что содержит подстроки `расчеты по дог` и `комис`. При этом список меток commission extractor содержит, среди прочего, литерал `комиссия`, но не отдельную форму `комиссии` или фразу `за вычетом комиссии`. Фактический результат воспроизводимо не выделяет `1614.08` в отдельный code 3 и не прибавляет его к code 5. Это согласуется с пробелом Kotlin exact-теста, но не изменяет контрактное ожидание.

## Тестовые данные и acceptance-ready scope

- Reproducer использует синтетический Kafka event P7: payer account `30232...`, amount `61386.92`, commission literal `1614.08`; реальные банковские payload и персональные данные из Jira не копировались.
- В blocked worktree общий `KafkaCategorizerClient` назначает уникальные correlation IDs и ждёт результат не более `30.0` секунд.
- Незакоммиченные `pytest.ini`, `tests/kafka/categorizer/test_acquiring_incoming_4_4_1_fns.py` и `P7_PKAUSN_1883_DOGOVORU.json` сохранены только как диагностический reproducer. Они намеренно отсутствуют в acceptance-ready ветке до продуктового решения и успешного GREEN.
- Cleanup consumer-flow не предусмотрен; средовая зависимость Kafka отражена в ledger.

## Loop ledger

| id | scope | feature | source | source_confidence | user_story | expected_behavior | scenario_type | test_data | current_coverage | status | defect_class | fix | verification | risk | owner_next_step |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QL-1883-01 | PKAUSN-1883 / ACQUIRING_INCOMING_4_4_1_FNS | Полная форма маркера договора и точная комиссия | Jira PKAUSN-1883; MR !254 `28caabe41f2ed6fde57340f36bbca3c32dfbd877`; Liquibase 4.4.1; enabled `categorizer.rules` | primary | Как получатель эквайрингового зачисления, я ожидаю распознавание полной формы `расчеты по договору` с комиссией | Применяется target rule; markup точно равен `3=1614.08` и `5=63001.00`; code 1 отсутствует | positive | Synthetic P7 в blocked worktree; account `30232...`; amount `61386.92`; phrase `За вычетом комиссии 1614.08` | partial | TRIAGED | product_bug | QA assertion не ослаблен; test/P7 не включены в acceptance-ready chain | GREEN attempt: `1 failed, 3 passed`; actual только `5=61386.92`; independent isolated repeat: `1 failed in 6.97s`, тот же actual | Продукт теряет комиссию и занижает восстановленную базу; defect ещё не исправлен | dev |
| QL-1883-02 | PKAUSN-1883 / ACQUIRING_INCOMING_4_4_1_FNS | Обратная совместимость `расчеты по дог.` | Jira PKAUSN-1883; MR !254; Liquibase condition `расчеты по дог` + `комис` | primary | Существующая сокращённая форма с точкой должна продолжить работать | Target rule применяется; markup точно равен `3=1614.08` и `5=63001.00`; code 1 отсутствует | regression | Тот же P7, purpose заменён на `Расчеты по дог. ... Комиссия 1614.08` | partial | TESTED_PASSING | none | Reproducer сохранён, но исключён из acceptance-ready chain из-за stop-signal общего marker run | Сценарий прошёл в GREEN attempt; общий итог marker `1 failed, 3 passed` | Покрытие пока не закоммичено; повтор после продуктового fix обязателен | qa |
| QL-1883-03 | PKAUSN-1883 / ACQUIRING_INCOMING_4_4_1_FNS | Регистронезависимость нового маркера | Jira PKAUSN-1883; MR !254; Liquibase `containsAllIgnoreCase` | primary | Полная форма договора и комиссии в смешанном регистре должна распознаваться | Target rule применяется; markup точно равен `3=1614.08` и `5=63001.00`; code 1 отсутствует | boundary | Тот же P7; mixed-case `рАсЧеТы По ДоГоВоРу ... КоМиСсИя 1614.08` | partial | TESTED_PASSING | none | Reproducer сохранён, но исключён из acceptance-ready chain из-за stop-signal общего marker run | Сценарий прошёл в GREEN attempt; общий итог marker `1 failed, 3 passed` | Покрытие пока не закоммичено; повтор после продуктового fix обязателен | qa |
| QL-1883-04 | PKAUSN-1883 / ACQUIRING_INCOMING_4_4_1_FNS | Обязательность маркера комиссии | Jira PKAUSN-1883; MR !254; Liquibase condition `расчеты по дог` + `комис` | primary | Назначение с договором, но без `комис`, не должно попасть в target rule | `ACQUIRING_INCOMING_4_4_1_FNS` не применяется; случайное fallback-правило не фиксируется | negative | Тот же P7; purpose `Расчеты по договору Э-1822-У без удержаний` | partial | TESTED_PASSING | none | Добавлен диагностический branch guard только в blocked worktree | Сценарий прошёл в GREEN attempt; общий итог marker `1 failed, 3 passed` | Возможен иной корректный fallback; committed coverage отсутствует | qa |
| QL-1883-05 | PKAUSN-1883 / Kafka response correlation | Асинхронная корреляция результата | QA client `src/clients/kafka.py`; marker evidence blocked worktree | secondary | Каждый сценарий должен получить ответ именно на своё синтетическое сообщение | Уникальные IDs связывают request/response; ожидание bounded; found result доступен для assertions | async | Synthetic P7; IDs назначаются общим клиентом; timeout `30.0` | partial | TESTED_PASSING | none | Общий Kafka client не менялся; механизм только переиспользован в reproducer | Все четыре marker-сценария получили результат; exact case дошёл до business assertion; `1 failed, 3 passed` | Нет явного cleanup; Kafka/consumer влияют на доступность прогона | qa |
| QL-1883-06 | PKAUSN-1883 / product Kotlin coverage | Точная проверка `За вычетом комиссии` | Product Kotlin test на merge commit `e1d3a107168f1345545ac4dbe87311629a347203`; соседний exact amount test | primary | Продуктовый regression test должен доказать выделение комиссии для точной Jira-фразы | Для `За вычетом комиссии 1614.08` тест утверждает code 3 = `1614.08`, code 5 = `63001.00` и отсутствие code 1 | regression | Product synthetic operation: account `30232...`, amount `61386.92`, exact Jira phrase | partial | TRIAGED | test_bug | Product Kotlin code не изменялся; gap задокументирован для владельца продукта | Source review: exact deduction test проверяет только rule, один code 5 и no code 1; соседний `Комиссия` test проверяет суммы | Пробел позволяет продуктовой регрессии оставаться зелёной | dev |

## TDD и проверки

### Baseline

- Унаследованный acquiring-модуль до правок PKAUSN-1883: `14 passed, 1 skipped in 29.01s`.
- Единственный skip — существующий legacy N2 вне scope PKAUSN-1883.

### RED

- Команда: `pytest -m pkausn_1883 -v` через репозиторный `.venv` и `.env`.
- Результат до создания P7 fixture: `4 failed, 1828 deselected in 7.15s`.
- Все четыре падения — ожидаемый TDD RED `FileNotFoundError: P7_PKAUSN_1883_DOGOVORU.json`; ошибок import/collection не зафиксировано.

### GREEN attempt и triage

- Marker после добавления P7: `1 failed, 3 passed, 1828 deselected in 13.82s`.
- Прошли legacy `расчеты по дог.`, mixed-case и negative без обязательного `комис`.
- Exact full-form case применил target rule, но actual markup равен только `{('5', 61386.92)}` вместо `{('3', 1614.08), ('5', 63001.00)}`.
- Изолированный повтор implementer: `1 failed in 7.76s`, тот же actual.
- Независимый isolated rerun reviewer: `1 failed in 6.97s`, тот же actual. Verdict: `product_bug`, high confidence.

### Stop-signal и незапущенные gates

- Combined acquiring module retest: `NOT_RUN` — GREEN не достигнут.
- Combined marker `pkausn_1882 or pkausn_1883`: `NOT_RUN` — GREEN не достигнут.
- Ruff check / format-check / mypy / collect-only: `NOT_RUN` — downstream gates остановлены после product defect.
- Secret gate для незакоммиченного test/P7 scope: `NOT_RUN` по тому же stop-signal; raw diff вручную проверен на scope, секреты в отчёт не переносились.
- `git diff --check` в blocked worktree: exit code `0`.
- Commit marker/test/P7: `NOT_RUN`; acceptance-ready ветка намеренно не содержит эти изменения.
- Тесты в docs-only ветке отчёта не запускались по её ограниченному ownership; выполняются только diff, schema, scope и secret checks документа.

## Независимый review и решение

- Reviewer независимо повторил exact case и получил тот же functional mismatch.
- Классификация `product_bug` дана с высокой уверенностью: target condition и Kafka correlation работают, strict markup assertion стабильно падает, а immutable Liquibase contract задаёт отдельные code 3 и code 5 computations.
- Assertion под фактический дефект не адаптировался. До продуктового исправления или явного решения владельца контракта QA test/P7 не следует добавлять в основную цепочку как зелёное покрытие.
- Следующий шаг владельца продукта: расширить commission extractor для exact Jira-фразы либо документированно изменить контракт. Затем QA должен вернуть строгий reproducer в acceptance-ready chain и выполнить marker, combined module, static и review gates.

## Риски и ограничения

- Бизнес-риск открыт: для назначения `За вычетом комиссии` комиссия не выделяется, а восстановленная база остаётся равной исходному amount.
- Acceptance-ready ветка безопасна для линейного объединения с соседними задачами, потому что не содержит падающего marker/test/P7; сам defect при этом не закрыт.
- Blocked worktree нужно сохранять до передачи reproducer владельцу продукта или до явного решения об архивировании. Автоматически merge/push его изменений запрещён.
- Jira/GitLab запись и bug creation требуют отдельного external-write approval и в рамках этого цикла не выполнялись.

## Текст для журнала времени

Проведён contract-first QA loop по PKAUSN-1883: сопоставлены Jira, GitLab MR !254 (content `28caabe41f2ed6fde57340f36bbca3c32dfbd877`, merge `e1d3a107168f1345545ac4dbe87311629a347203`), Liquibase-правило 4.4.1, включённая запись `categorizer.rules` и Kotlin-покрытие продукта. Спроектированы и проверены полная форма `расчеты по договору`, legacy `расчеты по дог.`, mixed-case и отрицательный сценарий без обязательного `комис`, а также асинхронная Kafka-корреляция. Выполнены baseline acquiring-модуля (`14 passed, 1 skipped`), TDD RED (`4 FileNotFoundError`), marker GREEN attempt (`1 failed, 3 passed`) и независимый isolated repeat (`1 failed in 6.97s`). Стабильно воспроизведено расхождение: вместо code 3 = `1614.08` и code 5 = `63001.00` возвращается только code 5 = `61386.92`; verdict — `product_bug`, high confidence. Строгие assertions не ослаблялись, downstream gates остановлены по stop-signal, а test/P7 оставлены незакоммиченными в blocked worktree и исключены из acceptance-ready цепочки. Подготовлен отдельный ledger со статусом `DONE_WITH_CONCERNS`; merge, push и внешние записи не выполнялись.
