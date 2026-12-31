# Ежедневный QA loop — 2026-07-22

Режим: `single-task`. Задача: PKAUSN-1884. Jira используется для traceability; ожидаемое поведение подтверждено актуальным комментарием разработки, diff исправления в GitLab, схемой БД и read-only анализом `ausn-core`.

| id | scope | source | source_confidence | expected_behavior | scenario_type | test_data | current_coverage | status | verification | risk | owner_next_step |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QL-1884-01 | Автоматическое формирование ежедневной статистики | Jira PKAUSN-1884; GitLab MR !613, commit `b5844aab`; `DailyStatisticsJob`, `DailyStatisticsService`, миграция `daily_statistics_report`; тестовая БД | primary | Ежедневно в 08:00 Asia/Barnaul (`01:00 UTC`) создаются четыре отчёта за текущую дату; в БД присутствуют четыре уникальные записи `(report_type, report_date)`, созданные в часовом окне 01:00 UTC | post-fix-retest, integration, regression | Текущая дата БД, `created_at` и фактические записи `daily_statistics_report`; проверка opt-in после времени запуска | automated | RETESTED_FAIL | На 2026-07-22 после 13:00 Asia/Barnaul запрос за `CURRENT_DATE` вернул 0 записей; pytest: 1 failed, 2 passed, 1 skipped. MR !613 был слит в `develop` позднее, в 16:45 Asia/Barnaul | Плановый запуск произошёл до merge исправления, поэтому текущий результат не доказывает и не опровергает новый cron на развёрнутой версии | После deployment повторить opt-in тест на следующем плановом запуске и подтвердить четыре записи, созданные в 01:00 UTC |
| QL-1884-02 | Схема и инварианты хранения | Миграция `2026-07-13__create-daily-statistics-report.xml`; Jira PKAUSN-1884; тестовая БД | primary | Контрактные колонки и unique index присутствуют; типы/status валидны; для `SENT` заполнен `sent_at`; повторный запуск обновляет запись за дату | regression, integration | Схема и существующие строки БД | automated | RETESTED_PASS | Два read-only DB-теста прошли; последние четыре записи за 2026-07-21 имеют `SENT`, `retry_attempts=0`, `error_message IS NULL` | Последние строки не доказывают запуск 22 июля | Сохранить проверки в регрессии |
| QL-1884-03 | Формирование XLSX и доставка email | Jira PKAUSN-1884; GitLab MR !613, commit `b5844aab`; реализации Excel builders/mail sender | primary | ИНН записывается как текст; `updated_at` — дата/время; период НДФЛ — даты; ошибка операции берётся из `refusalToAccept`; имена файлов содержат актуальные статусы | end-to-end, post-fix-retest | Реальный tooling POST, строки БД и четыре полученных XLSX | automated + artifact analysis | RETESTED_PASS | POST 2026-07-22 18:02 Asia/Barnaul: HTTP 200, pytest PASS; четыре строки `SENT`. XLSX: 5 / 732 / 106 / 78 строк; Text format ID 49 для ИНН/идентификаторов/текста, Date ID 14 для периода НДФЛ, DateTime ID 22 для `updated_at`; статусы и допустимые пропуски совпадают с БД; MD5 нормализованного содержимого всех четырёх файлов совпал с JSON БД | Суффикс `(1)` у двух локальных файлов добавлен при повторном скачивании и не относится к имени вложения | Сохранить проверку в регрессии; повторить после следующих изменений Excel builders |

## Подтверждённый обновлённый контракт

- Плановый запуск: `08:00 Asia/Barnaul`, то есть `01:00 UTC`; retry-окно `09:00–12:00 Asia/Barnaul`, максимум три повтора только для сетевых/почтовых ошибок.
- Типы: `AUSN_CLIENTS`, `FAILED_OPERATIONS`, `FAILED_REGISTRATIONS`, `FAILED_PIT_REPORTS`.
- Одна актуальная строка на `(report_type, report_date)`; повторная отправка намеренно обновляет строку.
- Пустые ID допустимы, если ошибка возникла до создания сущности; пустой `refusal_to_accept` допустим, если ФНС не вернула описание.
- Ожидаемые имена вложений по последнему diff: `АУСН-клиенты.xlsx`, `Операции со статусом FAILED.xlsx`, `Регистрации со статусом ERROR, INTERNAL_ERROR.xlsx`, `НДФЛ-отчеты со статусом FAILURE, TECH_FAILURE.xlsx`.
- Форматы: ИНН — текст, `updated_at` — дата/время, период НДФЛ — даты; поле ошибки операции строится из `refusalToAccept`.

## Краткий баг-репорт: автоматический запуск не подтверждён

- Тестовые данные: тестовая БД `ausn-core`, дата БД `2026-07-22`, время проверки позже 08:00 Asia/Barnaul.
- Сценарий: включить `RUN_DAILY_STATISTICS_SCHEDULE_TEST=1` и выполнить `tests/db/test_daily_statistics_report_persistence.py`.
- Ожидаемый результат: за `CURRENT_DATE` существуют четыре записи всех контрактных типов, а их `created_at` попадает в часовое окно 01:00 UTC. Статус может быть `CREATED`, `SENT` или `FAILED`; доставка и retry проверяются отдельно.
- Фактический результат: запрос вернул пустой список; проверка упала на сравнении ожидаемого набора типов с `set()`.

## Выполненные проверки

```powershell
$env:RUN_DAILY_STATISTICS_SCHEDULE_TEST='1'
.venv\Scripts\python.exe -m pytest tests\db\test_daily_statistics_report_persistence.py -q
```

Результат cron-проверки: `1 failed, 2 passed, 1 skipped` — до ручного запуска записей за текущую дату не было.

После отдельного approval выполнен email E2E:

```powershell
$env:RUN_DAILY_STATISTICS_EMAIL_TEST='1'
.venv\Scripts\python.exe -m pytest tests\db\test_daily_statistics_report_persistence.py::TestDailyStatisticsReportPersistence::test_force_generation_persists_and_sends_all_report_types -vv
```

Результат: `1 passed`; POST вернул HTTP 200. В БД за 2026-07-22 сохранены четыре строки `SENT` с количеством элементов 5 / 732 / 106 / 78. Полученные XLSX проверены: имена, статусы, форматы и содержимое соответствуют обновлённому контракту и JSON БД.

## Источники и ограничения

- Актуализированы 21 репозиторий из `C:\work\ausn`; изменения получены в `ausn-frontend`, `ausn-core`, `ausn-dbo-integration`, `ausn-front-module`.
- Индексы SocratiCode обновлены для четырёх изменившихся проектов; watcher-ы остановлены. Индексы QA-проекта и зеркала проверены.
- Jira и GitLab доступны. В Confluence отдельный контракт по PKAUSN-1884 не найден.
- MR !613 слит в `develop` merge-коммитом `f399b355`; локальный `C:\work\ausn\ausn-core` обновлён до `540fe8e0`, индекс SocratiCode актуализирован и watcher остановлен. Deployment API GitLab возвращает `403`, поэтому момент развёртывания на тестовом стенде не доказан.
- После отдельного approval выполнен один принудительный POST, отправляющий email. Комментарии и push не выполнялись.

## Отчёт для журнала учёта времени

PKAUSN-1884 — актуализация исходников и индексов, анализ Jira/GitLab/БД, сверка обновлённого контракта, добавление opt-in интеграционного теста cron, post-fix ретест и одобренный реальный запуск генерации/отправки. Ручной POST завершился HTTP 200, четыре отчёта сохранены как `SENT`; свежие XLSX проверены по именам, статусам, Excel-форматам и полному нормализованному содержимому — расхождений с JSON БД нет. Автоматический cron требует повторной проверки на следующем плановом запуске после deployment исправления.
