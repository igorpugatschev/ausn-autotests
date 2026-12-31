# QA loop: очистка исторических операций Faktura

Дата: 2026-07-30
Режим: `$ausn-qa-loop`, `single-task`
Статус: `DONE_WITH_CONCERNS`

## Контракт и источники

- Первичный контракт: Jira PKAUSN-1176 — удалять из `faktura_operations`
  данные старше двух недель в `dbo-integration`.
- Реализация: read-only исходники и SocratiCode по
  `C:\work\ausn\ausn-dbo-integration`, commit `eb9155a`.
- Runtime evidence: PostgreSQL `dbo-integration`, схема
  `ausn_dbo_integration`; ShedLock и агрегаты таблицы без чтения payload.

Массовое обновление всех репозиториев `C:\work\ausn` не выполнялось из-за
ограничения approval. Релевантный checkout совпадал с локальным
`origin/develop`; индекс SocratiCode обновлён, watcher остановлен.

## Loop ledger

| id | scope | feature | source | source_confidence | user_story | expected_behavior | scenario_type | test_data | current_coverage | status | defect_class | severity | severity_reason | recommended_priority | priority_status | priority_confirmed_by | release_impact | workaround | fix | verification | risk | owner_next_step |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QL-FOR-001 | faktura-operation-retention | Граница хранения | Jira PKAUSN-1176; исходники; БД | primary | Исторические операции не должны храниться дольше двух недель | Cleanup удаляет `created_at < now - 14 days` | boundary, scheduled | Read-only source, ShedLock и агрегаты стенда; данные не создавались и cleanup не требовался | partial | TRIAGED | product_bug | S3 | После подтверждённого запуска осталось 22 строки старше 14 дней | P2 | preliminary | not_confirmed | Риск релиза 1.10.0 должен принять владелец; решение не принято | Явный deployment override `P2W` до исправления дефолта, если согласован эксплуатацией | Требуется `P2W` и component boundary test | Source guard — xfail; SQL aggregate — 22 строки старше 14 дней | Проверка не выполняет cleanup и не доказывает удаление на границе после фикса | dev |
| QL-FOR-002 | faktura-operation-retention | Регламентный запуск | Исходники job; ShedLock | secondary | Cleanup выполняется по расписанию и с блокировкой | Daily cron связан с job, запуск фиксируется ShedLock | scheduled | Read-only source и ShedLock; cleanup не требуется | covered | TESTED_PASSING | none | none | none | none | none | not_confirmed | none | none | Не требуется | Source-contract PASS; `locked_at=2026-07-30T00:00:00.949Z` | Graylog-сообщение cleanup не найдено | qa |

## QA-артефакт

`tests/integration/test_faktura_maintenance_and_payment_logging.py` содержит
source-config guard для дефолта `P2W` и отдельную обычную проверку
scheduler/ShedLock. Только guard помечен `xfail(strict=True)`; после исправления
`XPASS` потребует снять метку. Удаление на 14-дневной границе должно быть
подтверждено компонентным и стендовым post-fix retest.

## Targeted quality gate

- pytest на финальной логике: retention source guard — ожидаемый `xfail`,
  scheduler guard после единственного исправления test literal — PASS;
  соседний payment logging guard — PASS;
- Ruff check — PASS;
- Ruff format check — PASS после одного исправления форматирования;
- mypy — `Success: no issues found in 1 source file`;
- общая проверка кодировки всё ещё FAIL на ранее существовавших декораторах в
  других тестах; новый файл после исправления в списке нарушений отсутствует;
- тяжёлые product/Kafka/API-прогоны не выполнялись.

## Отчёт для журнала времени

PKAUSN-1176: изучен Jira-контракт, реализация cleanup, компонентный тест,
конфигурация и стендовая БД. Подтверждено выполнение job, но обнаружено
расхождение `P2M` против требуемых двух недель; в таблице осталось 22 записи
старше 14 дней. Подготовлены строгая регрессионная проверка, loop ledger и
баг-репорт; targeted pytest дал ожидаемый `xfail`. Итог:
`DONE_WITH_CONCERNS`, подтверждён `product_bug`.
