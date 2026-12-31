# QA loop: корреляционное логирование черновика платежа Faktura

Дата: 2026-07-30
Режим: `$ausn-qa-loop`, `single-task`
Статус: `DONE_WITH_CONCERNS`

## Контракт и источники

- Первичный контракт: Jira PKAUSN-1902 и комментарий «Что проверить».
- Реализация: read-only исходники и SocratiCode по
  `C:\work\ausn\ausn-front-gateway`, commit `dfe122d`.
- Runtime evidence: Graylog за 14 дней, logger
  `FakturaPaymentDelegate`, приложение `*-front-gateway-dev`.

Массовое обновление всех репозиториев `C:\work\ausn` не выполнялось из-за
ограничения approval. Релевантный checkout совпадал с локальным
`origin/develop`; индекс SocratiCode обновлён, watcher остановлен.

## Loop ledger

| id | scope | feature | source | source_confidence | user_story | expected_behavior | scenario_type | test_data | current_coverage | status | defect_class | severity | severity_reason | recommended_priority | priority_status | priority_confirmed_by | release_impact | workaround | fix | verification | risk | owner_next_step |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QL-FPL-001 | faktura-draft-payment-logging | INFO выбранного счёта | Jira PKAUSN-1902; исходники; Graylog | primary | Сопровождение видит счёт, выбранный для черновика | INFO содержит inn, paymentType, payerAccountId, accountNumber, accountsNumber и коррелирует payerAccountId с DTO | positive | Существующие стендовые сообщения; данные не создавались и cleanup не требуется | partial | DONE_WITH_CONCERNS | none | none | none | none | none | not_confirmed | Не определено без полной runtime correlation | Поиск по inn и выбранному account context | Не требуется | Source guard проверяет log args и `payerAccountId = orgInfo.uid.toLong()`; Graylog подтверждает INFO | Исходящий request payload не перехвачен; accountNumber runtime не сопоставлен с Faktura request | qa |
| QL-FPL-002 | faktura-draft-payment-logging | WARN ошибки валидации | Jira PKAUSN-1902; исходники | primary | Ошибка валидации сохраняет контекст выбранного счёта | WARN `Payment validation failed` содержит inn, payerAccountId, accountNumber | negative | Product test использует локальные gateway/WireMock; live-вызов требует отдельного approval | partial | BLOCKED | none | none | none | none | none | not_confirmed | Не определено | none | Source guard проверен; найден component test с validation error | За 14 дней WARN в Graylog нет; isolated Gradle-run не вернул test result за 3 минуты | Live external-write не разрешён; product gate завершился timeout до XML results | human |
| QL-FPL-003 | faktura-draft-payment-logging | Несколько счетов | Jira PKAUSN-1902; исходники | primary | При нескольких счетах логируется выбранный счёт и общее количество | Один выбранный account и корректный `accountsNumber > 1` | boundary | Product test формирует три WireMock-счёта; live-вызов требует утверждённого клиента | partial | BLOCKED | none | none | none | none | none | not_confirmed | Не определено | none | Найден component test `accountsNumber=3`; log mapping проверен статически | В Graylog только `accountsNumber=0/1`; isolated Gradle-run не вернул result | Нет runtime-корреляции выбранного счёта и INFO при `accountsNumber > 1` | human |

## QA-артефакт

`tests/integration/test_faktura_maintenance_and_payment_logging.py` строго
проверяет оба шаблона и передачу `orgInfo.uid`, `orgInfo.account`,
`orgInfo.accountsNumber`, а также использование `orgInfo.uid` в
`payerAccountId` исходящего DTO без привязки имени теста к Jira. Это
source-contract guard, а не полная runtime correlation.

## Targeted quality gate

- pytest на финальной логике: INFO/WARN source-contract guard — PASS;
  scheduler guard — PASS после единственного повтора его test-literal fix;
  retention source guard — ожидаемый `xfail`;
- Ruff check и format check — PASS;
- mypy — `Success: no issues found in 1 source file`;
- общий encoding gate остаётся красным только на ранее существовавших
  декораторах других тестов; новый файл нарушений не добавляет;
- внешний Faktura не вызывался;
- изолированный product gate для `FakturaPaymentErrorLoggingTests`,
  `FakturaPaymentTests`, `FakturaAccountsNumberTests` сначала не стартовал из-за
  сетевой песочницы, затем единственный повтор завершился timeout через
  3 минуты без XML result. Остаточных Gradle/Java-процессов нет, временная копия
  удалена; повторных запусков не выполнялось.

## Отчёт для журнала времени

PKAUSN-1902: изучены Jira-критерии, реализация gateway и Graylog. Подтверждены
реальные INFO-сообщения ENS/OSS с inn, paymentType, payerAccountId,
accountNumber и accountsNumber; статически подтверждён WARN-шаблон и источник
всех полей. Негативный сценарий и клиент с несколькими счетами не запускались,
поскольку внешний вызов требует approval, а локальный targeted product gate не
вернул результат за установленный бюджет. Подготовлены регрессионная проверка и
loop ledger. Итог: `DONE_WITH_CONCERNS`.
