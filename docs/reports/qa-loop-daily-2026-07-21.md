# Ежедневный QA loop — 2026-07-21

Режим оркестрации: `single-task`; внутри выполнены три последовательных `single-feature` scope. Jira используется только для traceability. Исходники `C:\work\ausn` после актуализации анализировались read-only. Одобренный tooling POST для ежедневной статистики выполнен, вернул `200`, и письмо с четырьмя XLSX-вложениями получено. Также выполнены два одобренных restart POST (`bind` и `unbind`); оба завершились HTTP 404, поэтому интеграционные процессы не запустились. Другие внешние записи и вызовы, способные запустить интеграционный процесс, не выполнялись.

| id | scope | source | source_confidence | expected_behavior | scenario_type | test_data | current_coverage | status | verification | risk | owner_next_step |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QL-001 | Выдача деталей операции: `taxDocDate` | `C:\work\ausn\ausn-api\admin-backend\openapi.yaml` (`taxDocDate`, `format: date`, `nullable: true`); `C:\work\ausn\ausn-front-module\...\TaxDocDateNormalizer.kt`; Jira PKAUSN-1892 (`In Test`) | primary | Для исходных `"0"` и неразбираемой строки `body.paymentDocument.taxDocDate` возвращается как `null`; остальные данные операции доступны с HTTP 200 | boundary, regression, controlled-data, post-fix-retest | Две временные валидные операции front-module со статусом `OK`, направлением `UNKNOWN` и значениями `taxDocDate = "0"` / `"unparsable_string"`; cleanup и SQL count `0` проверяются в `finally` | automated | RETESTED_PASS | После merge `54839dd` и исправления test-data fixture свежий targeted pytest с `RUN_TAX_DOC_DATE_DB_TESTS=1`: 2 PASS за 17.21 s; оба GET вернули HTTP 200 и `taxDocDate: null`; cleanup подтверждён | Первые post-fix запуски давали ложный HTTP 500 из-за невалидных fixture-полей `status='ACCEPTED'` и `cash_flow_direction=NULL`; Graylog подтвердил причины до выполнения normalizer | Сохранить строгую проверку `null` в регрессии; XFAIL больше не требуется |
| QL-002 | Хранение и доставка ежедневной статистики | Комментарий разработки в Jira PKAUSN-1884; миграция `C:\work\ausn\ausn-core\src\main\resources\database\migrations\2026\2026-07-13__create-daily-statistics-report.xml`; entity/repository/service/jobs | primary | В 08:00 собираются четыре отчёта, сохраняются в `daily_statistics_report`, формируются в XLSX и отправляются email. Ошибки сети/отправки повторяются ежечасно с 09:00 до 12:00, максимум 3 попытки; ошибки данных не ретраятся. Таблица имеет unique index `(report_type, report_date)` и контрактные поля/status; контрактные имена вложений: `ausn_clients.xlsx`, `failed_operations.xlsx`, `failed_registrations.xlsx`, `failed_pit_reports.xlsx` | positive, regression, end-to-end | Реальный одобренный tooling POST; записи за текущую дату в БД; четыре полученных почтовых XLSX | covered | DONE_WITH_CONCERNS | Tooling POST: `200`; 4/4 записи `SENT`; письмо и 4 вложения получены; строки XLSX совпадают с JSON БД: 4 / 732 / 102 / 78; дубликатов полных строк нет | Имена вложений русские и не совпадают с контрактом; 12-значные ИНН отображаются в scientific notation; `updated_at` отображается Excel serial; у 732/732 операций пустая колонка ошибки; встречаются null ID/error; retry-ветки не форсировались | Завести дефекты на имена/форматирование и уточнить обязательность error/ID; retry-политику тестировать через SMTP stub |
| QL-003 | Admin restart процессов привязки/отвязки | `C:\work\ausn\ausn-api\admin-backend\openapi.yaml`; `core-integration\openapi.yaml`; core/admin controller tests; Confluence page 191365917 как устаревшая provenance; Jira PKAUSN-1674 | primary | Generic POST `/{processType}/restart` для `bind`/`unbind` возвращает 404, если не найден неуспешный процесс/налогоплательщик | negative, regression | Случайный checksum-valid 12-значный ИНН; перед POST подтверждается отсутствие профиля | covered | DONE | Динамический `/auth/login` с provider `KEYCLOAK`: 200; approved live POST `bind/restart`: 404; `unbind/restart`: 404; targeted pytest: 2 passed; auth unit suite: 5 passed | Preflight SELECT не исключает race, но использованы отсутствующие checksum-valid ИНН и оба запроса завершились 404 без запуска процесса | Сохранять dynamic admin-auth обязательным для всех admin API тестов; static-only конфигурацию блокировать до HTTP-вызова |

## Проверки

```powershell
& 'C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe' -m pytest tests\api\test_uc07_operations.py tests\api\test_admin_taxpayer_process_restarts.py tests\db\test_daily_statistics_report_persistence.py --collect-only -q
& 'C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe' -m ruff check tests\api\test_uc07_operations.py tests\api\test_admin_taxpayer_process_restarts.py tests\db\test_daily_statistics_report_persistence.py
```

## Заблокированные сценарии

- `POST /v1/tooling/force-daily-statistics-report` выполнен один раз после явного approval пользователя: получен `200`, четыре записи имеют статус `SENT`.
- Успешный live restart `bind`/`unbind` не выполнялся: он может инициировать FNS/Kafka flow.
- Postman не изменялся: pytest остаётся первичным артефактом, а безопасного отдельного Postman-контракта для DB schema нет.

## Подтверждённый контракт PKAUSN-1884

- Типы: `AUSN_CLIENTS`, `FAILED_OPERATIONS`, `FAILED_REGISTRATIONS`, `FAILED_PIT_REPORTS`.
- Ручной запуск: `POST /v1/tooling/force-daily-statistics-report`, без тела и параметров; после завершения отправки ожидается `200 OK`.
- Письмо: тема `Ежедневный отчёт АУСН — <YYYY-MM-DD>`, HTML-текст `Ежедневный отчёт АУСН. Детали во вложенных XLSX-файлах.`.
- Вложения: `ausn_clients.xlsx`, `failed_operations.xlsx`, `failed_registrations.xlsx`, `failed_pit_reports.xlsx`.
- Получатель и отправитель заданы конфигурацией реализации; конкретные адреса не закрепляются в автотесте и не копируются в ledger как тестовые данные.
- End-to-end запуск выполнен после отдельного approval. Независимая проверка содержимого доставленного письма и XLSX остаётся за владельцем почтового ящика либо требует почтового test stub/connector.
