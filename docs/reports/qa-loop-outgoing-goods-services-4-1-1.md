# QA loop: исходящая оплата товаров, работ или услуг

Дата: 2026-07-17
Статус: DONE

## Источники контракта

- Primary: GitLab MR `ausn-categorizer!256`, актуальный Liquibase `rule-4.1.1-outgoing_goods_services.xml`, запись `categorizer.public.rules` и индекс SocratiCode `C:\work\ausn\ausn-categorizer`.
- Traceability: Jira `PKAUSN-1799` — новые префиксы `40502`, `40602` и пять наборов маркеров назначения платежа.
- Специализированная страница Confluence для задачи не найдена. Общая страница по категоризации устарела и конфликтует с runtime-контрактом, поэтому для expected behavior не использовалась.

## Loop ledger

| id | scope | feature | source | source_confidence | user_story | expected_behavior | scenario_type | test_data | current_coverage | status | defect_class | fix | verification | risk | owner_next_step |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QL-001 | account prefix `40502` | Исходящая оплата товаров/услуг | Jira traceability + MR !256 + Liquibase + DB | primary | Категоризировать оплату с нового типа счёта | `OUTGOING_GOODS_SERVICES_4_1_1`, одна разметка, код `3`, сумма операции | positive | `P1.json`, меняется account | covered | RETESTED_PASS | none | Добавлен Kafka-кейс | live passed | нет | agent |
| QL-002 | account prefix `40602` | Исходящая оплата товаров/услуг | Jira traceability + MR !256 + Liquibase + DB | primary | Категоризировать оплату с нового типа счёта | `OUTGOING_GOODS_SERVICES_4_1_1`, одна разметка, код `3`, сумма операции | positive | `P1.json`, меняется account | covered | RETESTED_PASS | none | Добавлен Kafka-кейс | live passed | нет | agent |
| QL-003 | markers `опл` + `сог` + `дог` | Назначение платежа | Jira traceability + MR !256 + Liquibase + DB | primary | Распознавать оплату согласно договору | Целевое правило, код `3`, точная сумма | positive | `P1.json`, меняется paymentPurpose | covered | RETESTED_PASS | none | Добавлен Kafka-кейс | live passed | Условие перекрывается более общим `опл` + `дог` | agent |
| QL-004 | markers `опл` + `заказ` | Назначение платежа | Jira traceability + MR !256 + Liquibase + DB | primary | Распознавать оплату по заказу | Целевое правило, код `3`, точная сумма | positive | `P1.json`, меняется paymentPurpose | covered | RETESTED_PASS | none | Добавлен Kafka-кейс | live passed | нет | agent |
| QL-005 | markers `опл` + `заявк` | Назначение платежа | Jira traceability + MR !256 + Liquibase + DB | primary | Распознавать оплату по заявке | Целевое правило, код `3`, точная сумма | positive | `P1.json`, меняется paymentPurpose | covered | RETESTED_PASS | none | Добавлен Kafka-кейс | live passed | нет | agent |
| QL-006 | markers `опл` + `сч` | Назначение платежа | Jira traceability + MR !256 + Liquibase + DB | primary | Распознавать оплату по счёту | Целевое правило, код `3`, точная сумма | positive | `P1.json`, меняется paymentPurpose | covered | RETESTED_PASS | none | Добавлен Kafka-кейс | live passed | нет | agent |
| QL-007 | markers `опл` + `дог` | Назначение платежа | Jira traceability + MR !256 + Liquibase + DB | primary | Распознавать оплату по договору | Целевое правило, код `3`, точная сумма | positive | `P1.json`, меняется paymentPurpose | covered | RETESTED_PASS | none | Добавлен Kafka-кейс | live passed | нет | agent |
| QL-008 | legacy prefix `407` | Регрессия действующего контракта | Liquibase + DB | primary | Сохранить ранее поддержанный счёт | Целевое правило, код `3`, точная сумма | regression | `P1.json`, меняется account | covered | RETESTED_PASS | none | Добавлен точный regression-кейс | live passed | нет | agent |
| QL-009 | legacy prefix `40802` | Регрессия действующего контракта | Liquibase + DB | primary | Сохранить ранее поддержанный счёт | Целевое правило, код `3`, точная сумма | regression | `P1.json`, меняется account | covered | RETESTED_PASS | none | Добавлен точный regression-кейс | live passed | нет | agent |
| QL-010 | exclusion `обеспечение по гк` | Пересечение правил | MR !256 + Liquibase + DB | primary | Не поглощать обеспечительный платёж общим правилом | `SECURITY_DEPOSIT_OUTGOING_4_18_3`, одна разметка, код `5`, сумма операции | regression | `P1.json`, меняется paymentPurpose | covered | RETESTED_PASS | none | Добавлен точный overlap-кейс | live passed | низкий | agent |
| QL-011 | exclusion `обеспечения по гк` | Пересечение правил | MR !256 + Liquibase + DB | primary | Не поглощать обеспечительный платёж общим правилом | `SECURITY_DEPOSIT_OUTGOING_4_18_3`, одна разметка, код `5`, сумма операции | regression | `P1.json`, меняется paymentPurpose | covered | RETESTED_PASS | none | Добавлен точный overlap-кейс | live passed | низкий | agent |
| QL-012 | neighboring prefixes `40501`, `40601` | Границы префиксов | Jira traceability + Liquibase + DB | primary | Не расширять exact prefix до `4050*`/`4060*` | Целевое правило не срабатывает | boundary | `P1.json`, меняется account | covered | RETESTED_PASS | none | Добавлены два near-miss кейса | live passed | нет | agent |
| QL-013 | incomplete marker sets | Границы containsAll | Jira traceability + Liquibase + DB | primary | Не заменять containsAll на containsAny | Целевое правило не срабатывает без `опл` | negative | `P1.json`, меняется paymentPurpose | covered | RETESTED_PASS | none | Добавлены пять near-miss кейсов | live passed | Трёхмаркерное условие перекрыто `опл` + `дог` | agent |
| QL-014 | advance under construction contract | Регрессия существующего набора | Liquibase до и после MR !256 | primary | Корректно классифицировать аванс по договору подряда | `OUTGOING_GOODS_SERVICES_4_1_1`, одна разметка, код `3`, сумма операции | regression | `P16.json` | covered | RETESTED_PASS | test_bug | `N8.json` переименован в `P16.json` и переведён в positive-набор | `P16`: passed; полный модуль: `53 passed` | нет | agent |

## Решение по тестовым данным

Новые JSON-fixtures не создавались. Каждый новый кейс загружает валидный `P1.json`, меняет только контрактные поля, а `KafkaCategorizerClient.send_and_verify()` выполняет deep-copy и назначает уникальные идентификаторы. Это сохраняет структуру сообщения и не дублирует fixture-набор.

## Проверка и ограничения

- Позитивные, overlap и legacy сценарии: `11 passed, 35 deselected in 21.99s`.
- Near-miss сценарии: `7 passed, 46 deselected in 18.62s`.
- Исправленный `P16`: `1 passed, 52 deselected in 10.26s`; проверены правило, код `3` и сумма `120000.0`.
- Финальный полный модуль: `53 passed in 115.69s`.
- Первый запуск из worktree выявил инфраструктурную причину: игнорируемый `.env` отсутствует в worktree, поэтому PostgreSQL отклонял подключение без пароля. Повторные запуски выполнялись из основного QA-каталога с `--rootdir` worktree; секреты не копировались и не выводились.
- Postman не изменялся: контракт проверяется Kafka consumer-тестами, ручная коллекция вторична, а её регенерация создала бы несвязанный churn.
- Task-specific Confluence-контракт отсутствует, но primary runtime-источники согласованы. Merge, push и внешние комментарии не выполнялись по ограничению пользователя.
