# Баг-репорт: период хранения операций Faktura превышает две недели

## Summary

Плановая очистка `dbo-integration` оставляет операции Faktura старше
контрактных двух недель из-за дефолтного retention `P2M`.

## Expected

По Jira PKAUSN-1176 из `faktura_operations` удаляются данные старше двух недель.
После успешного планового cleanup строки с
`created_at < now() - interval '14 days'` отсутствуют.

## Actual

В `ausn-dbo-integration` дефолт
`jobs.faktura-operations-cleanup.retention-period` равен `P2M`.
После подтверждённого запуска cleanup в таблице оставались 22 строки старше
14 дней и ни одной строки старше двух месяцев.

## Test data

- Тип данных: существующие стендовые записи; QA новые данные не создавал.
- Identifiers: не сохранялись, проверялся только агрегат без payload и ИНН.
- Подготовка: не требуется.
- Cleanup/idempotency: read-only проверка, cleanup тестовых данных не требуется.

## Endpoint/topic/table

- Endpoint: не применимо.
- Topic: не применимо.
- Table: `ausn_dbo_integration.faktura_operations`.
- Component/service: `ausn-dbo-integration`,
  `FakturaOperationCleanupJob` и `FakturaOperationCleanupService`.

## Logs/evidence

- Pytest: source-config guard
  `test_faktura_operation_cleanup_default_retention_is_two_weeks` имеет
  ожидаемый `xfail` на текущем дефолте `P2M`.
- ShedLock: `cleanupFakturaOperations`,
  `locked_at=2026-07-30T00:00:00.949Z`.
- SQL evidence:

```sql
SELECT
  count(*) AS total_count,
  count(*) FILTER (
    WHERE created_at < now() - interval '14 days'
  ) AS older_than_14_days,
  count(*) FILTER (
    WHERE created_at < now() - interval '2 months'
  ) AS older_than_2_months,
  min(created_at) AS oldest_created_at
FROM ausn_dbo_integration.faktura_operations;
```

Результат: `total_count=57`, `older_than_14_days=22`,
`older_than_2_months=0`, `oldest_created_at=2026-06-22T07:39:01.325Z`.
Graylog-сообщение job за проверенный период не найдено.

## Reproduction command

```powershell
.venv\Scripts\python.exe -m pytest tests\integration\test_faktura_maintenance_and_payment_logging.py -q
```

SQL выполняется read-only через MCP PostgreSQL на сервере `dbo-integration`.

## Steps to reproduce

1. Проверить, что ShedLock содержит свежий запуск `cleanupFakturaOperations`.
2. Запустить source-config guard: он фиксирует `P2M` вместо `P2W`.
3. Выполнить приведённый агрегирующий SQL без чтения payload.
4. Сравнить `older_than_14_days` с нулём.

## Affected tests

- `tests/integration/test_faktura_maintenance_and_payment_logging.py::test_faktura_operation_cleanup_default_retention_is_two_weeks`
  — `xfail(strict=True)`.
- Продуктовый `FakturaOperationCleanupIntegrationTest` — содержит границы
  90 и 30 дней, соответствующие `P2M`, а не контрактным двум неделям.

## Impact

Исторические операции сохраняются дольше установленного срока. Это нарушает
регламент очистки и увеличивает объём сохраняемых данных; обработка текущих
операций при этом не блокируется.

## Severity и Priority

- **Severity:** S3.
- **Обоснование Severity:** подтверждено нарушение жизненного цикла данных без
  остановки основного пользовательского потока; на стенде найдено 22 лишние
  строки после запуска job.
- **Рекомендованный Priority:** P2.
- **Обоснование рекомендованного Priority:** задача входит в 1.10.0, дефект
  затрагивает регламент хранения и должен быть оценён до выпуска.
- **Статус Priority:** Предварительный.
- **Подтвердил Priority:** не подтверждён.
- **Влияние на релиз:** решение принимает владелец релиза; QA рекомендует
  исправить либо явно принять риск до 1.10.0.
- **Обходной путь:** согласованный эксплуатационный override
  `JOBS_FAKTURA_OPERATIONS_CLEANUP_RETENTION_PERIOD=P2W`.

## Verification status

- Статус: confirmed by source guard, ShedLock и read-only SQL.
- Почему статус выбран: дефолт `P2M` и оставшиеся строки старше 14 дней
  подтверждают одно и то же фактическое поведение.
- Для post-fix: изменить дефолт на `P2W`, скорректировать product boundary test,
  выполнить component test, дождаться одного job-run и повторить SQL. После
  `XPASS(strict)` удалить `xfail`.

Комментарии Jira/GitLab не публиковались.
