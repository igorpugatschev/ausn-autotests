# QA loop: перезапуск процесса постановки на учёт из админ-панели

## Статус

`DONE_WITH_CONCERNS` — тестовый модуль реализован и прошёл статические проверки,
но live-проверка девяти авторизованных сценариев заблокирована отсутствующей
конфигурацией динамической аутентификации администратора. Утверждения не
ослаблялись. Неавторизованный сценарий выполнен на стенде: `401` получен.

## Источник контракта и traceability

- Confluence `191365915`, версия 15.
- OpenAPI: `C:\work\ausn\ausn-api\admin-backend\openapi.yaml` и
  `C:\work\ausn\ausn-api\core-integration\openapi.yaml`.
- GitLab: `ausn-core!616`, content commit `b8ecfdff`, merge `85da1880`;
  `ausn-admin-backend!47`, content commit `7bee8bc`, merge `744c0ca`.
- Локальные read-only исходники: `RegistrationProcessRestartService`,
  `RegistrationProcessRules`, `RegistrationProcessService`,
  `RegistrationRequestService`, `RegistrationRestartControllerTest`,
  `ProcessRestartService`, `TaxpayersController`, `AusnCoreClient`,
  `RemoteServiceErrorInterceptor`.
- Дополнительно для подготовки данных прочитаны миграции и
  `registration_restart_test_data.sql` из `C:\work\ausn\ausn-core`: колонка
  `registration_process.request` содержит JSONB с исходной заявкой.
- Повторная проверка после review: `RegistrationApplicationMessage` использует
  Jackson-поле `registrationExpectedDate`; `RegistrationProcessRestartService`
  передаёт его в `registration_expected_date`, а
  `registration_request_date` заполняет новым `Instant.now()`.
- Jira `PKAUSN-1668` используется только как traceability требований.

## Изменения и тестовые данные

- `tests/api/test_admin_registration_restart.py`: 10 параметризованных
  REST/DB-проверок функционала перезапуска регистрации.
- Функциональная классификация: Allure «Администрирование регистрации» /
  «Перезапуск процесса постановки на учёт», маркеры `admin_api`, `rest_api`.
- Каждая fixture создаёт уникальный 12-значный ИНН и UUID исходного документа.
  Защита `try/finally` включается до первого `INSERT`.
- Очистка выполняется параметризованными SQL-запросами в порядке:
  `message_requests` по точному scalar JSON document ID, `process_history` по
  INN и `REGISTRATION`, `cancel_document` по INN, `registration_process` по
  INN, затем `profiles` по INN. Широкие `LIKE` не используются.
- Audit-запись `process_restart_requests` admin-backend не очищается: в
  QA-фикстурах нет доступа к БД admin-backend. Риск ограничен уникальными ИНН.

## Покрытые сценарии

| Сценарий | Проверки |
| --- | --- |
| `ERROR`, `INTERNAL_ERROR` | 200 без проверки тела; неизменность source row; ровно один новый процесс; новый UUID; `PROCESSING` / `REGISTRATION_ID_REQUESTED`; копирование tax object, непустой `registration_expected_date` и `request.registrationExpectedDate`; request JSON отличается только `id`; начальная запись `process_history` с string `entity_id`; ровно один `REGISTRATION_POST` с scalar JSON document ID. Для асинхронности применяется bounded polling. |
| `PROCESSING` | `409 ACTION_NOT_ALLOWED`; полные before/after snapshots процесса, истории и correlated сообщений равны. |
| `COMPLETED`, `REJECT` | `409 ACTION_NOT_ALLOWED` без побочных эффектов. |
| `cancel_document` типа `REGISTRATION` | `409 ACTION_NOT_ALLOWED` без побочных эффектов. |
| `request` SQL `NULL`, JSONB `null` | `409 ACTION_NOT_ALLOWED` без побочных эффектов. |
| Процесс без profile | `404` без побочных эффектов. |
| Без Authorization | Synthetic уникальный ИНН без seed; `401`. |

## Loop ledger

Следующая role-table — сводка хода работ. Она **не заменяет** обязательный
scenario ledger; полный ledger по сценариям и contract gaps приведён ниже.

| Этап/роль | Вход и источник | Действие и ownership | Evidence/проверка | Результат | Риск или handoff |
| --- | --- | --- | --- | --- | --- |
| Contract research | Переданный бриф, OpenAPI, GitLab commits, локальные core/admin sources | Зафиксированы endpoint, статусы, состояния и SQL-структура; изменений нет | `registration_restart_test_data.sql`, миграции core | Контракт применён | Содержание Confluence и реализаций расходится по response body |
| Test design | Авторитетный бриф | Спроектированы изолированные success/negative/auth сценарии и точные snapshots | 10 collected tests | Покрыты все обязательные автоматизируемые измерения | Неразрешённые измерения вынесены в contract gaps |
| Test implementation | Только `tests/api/test_admin_registration_restart.py` | Локальная fixture, SQL factory, polling, cleanup, assertions | TDD RED и static checks ниже | Реализовано | Live setup требует admin credentials |
| Review | Свежий diff и требования брифа | Исправлены тип `process_history.entity_id`, копирование `registration_expected_date` и неверное равенство `registration_request_date` | collect (10), `ruff`, `mypy`, `git diff --check` | Статические проверки PASS | Не подтверждён live-путь с авторизацией |
| Retest/handoff | QA worktree, base `4b4999f` | Выполнен свежий целевой pytest после исправлений | 1 passed, 9 setup errors in 1.89s | `DONE_WITH_CONCERNS` | Настроить динамический admin auth и повторить pytest |

### Scenario ledger

| id | scope | feature | source | source_confidence | user_story | expected_behavior | scenario_type | test_data | current_coverage | status | test_location | assertions/evidence | verification_result | risk / next_step |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| RR-01 | Admin REST + Core DB | Restart registration | OpenAPI, core/admin source, бриф | High | Администратор перезапускает `ERROR` регистрацию | 200; создаётся ровно один новый initial process | Positive | Уникальные INN/UUID, `ERROR`, valid request, `registrationExpectedDate=2026-07-01` | Automated | Blocked by environment | `test_restart_from_failed_process_creates_one_initial_process[error]` | Source неизменён; UUID/статус/stage/tax object/request/history/message request | Не выполнен live: admin auth setup error | Настроить admin auth и повторить pytest |
| RR-02 | Admin REST + Core DB | Restart registration | OpenAPI, core/admin source, бриф | High | Администратор перезапускает `INTERNAL_ERROR` регистрацию | То же поведение, что RR-01 | Positive | Уникальные INN/UUID, `INTERNAL_ERROR`, valid request | Automated | Blocked by environment | `test_restart_from_failed_process_creates_one_initial_process[internal-error]` | Полный набор RR-01, включая `registration_expected_date` | Не выполнен live: admin auth setup error | Настроить admin auth и повторить pytest |
| RR-03 | Admin REST + Core DB | Restart registration | Core rules, бриф | High | Администратор не может перезапустить активный процесс | `409 ACTION_NOT_ALLOWED`, без side effects | Negative / guard | Уникальный INN, `PROCESSING` | Automated | Blocked by environment | `test_active_process_is_rejected_without_side_effects[processing]` | Complete before/after snapshots process/history/correlated message | Не выполнен live: admin auth setup error | Настроить admin auth и повторить pytest |
| RR-04 | Admin REST + Core DB | Restart registration | Core rules, бриф | High | Администратор не может перезапустить завершённую регистрацию | `409 ACTION_NOT_ALLOWED`, без side effects | Negative / terminal | Уникальный INN, `COMPLETED` | Automated | Blocked by environment | `test_terminal_process_is_rejected_without_side_effects[completed]` | Complete before/after snapshots | Не выполнен live: admin auth setup error | Настроить admin auth и повторить pytest |
| RR-05 | Admin REST + Core DB | Restart registration | Core rules, бриф | High | Администратор не может перезапустить отклонённую регистрацию | `409 ACTION_NOT_ALLOWED`, без side effects | Negative / terminal | Уникальный INN, `REJECT` | Automated | Blocked by environment | `test_terminal_process_is_rejected_without_side_effects[reject]` | Complete before/after snapshots | Не выполнен live: admin auth setup error | Настроить admin auth и повторить pytest |
| RR-06 | Admin REST + Core DB | Restart registration | Core rules, бриф | High | Отмена регистрации блокирует перезапуск | `409 ACTION_NOT_ALLOWED`, без side effects | Negative / guard | Уникальный INN, `ERROR`, `cancel_document(REGISTRATION)` source document | Automated | Blocked by environment | `test_registration_cancel_document_blocks_restart_without_side_effects[registration-cancel]` | Complete before/after snapshots | Не выполнен live: admin auth setup error | Настроить admin auth и повторить pytest |
| RR-07 | Admin REST + Core DB | Restart registration | Core source, бриф | High | Перезапуск без сохранённой SQL request запрещён | `409 ACTION_NOT_ALLOWED`, без side effects | Negative / invalid state | Уникальный INN, `request = NULL` | Automated | Blocked by environment | `test_missing_stored_request_is_rejected_without_side_effects[sql-null]` | Complete before/after snapshots | Не выполнен live: admin auth setup error | Настроить admin auth и повторить pytest |
| RR-08 | Admin REST + Core DB | Restart registration | Core source, бриф | High | Перезапуск без сохранённой JSONB request запрещён | `409 ACTION_NOT_ALLOWED`, без side effects | Negative / invalid state | Уникальный INN, `request = 'null'::jsonb` | Automated | Blocked by environment | `test_missing_stored_request_is_rejected_without_side_effects[jsonb-null]` | Complete before/after snapshots | Не выполнен live: admin auth setup error | Настроить admin auth и повторить pytest |
| RR-09 | Admin REST + Core DB | Restart registration | Core source, бриф | High | Процесс без profile не может быть перезапущен | `404`, без side effects | Negative / missing entity | Уникальный INN, process есть, profile отсутствует | Automated | Blocked by environment | `test_process_without_profile_returns_not_found_without_side_effects[profile-absent]` | HTTP 404 и snapshots без изменений | Не выполнен live: admin auth setup error | Настроить admin auth и повторить pytest |
| RR-10 | Admin REST | Restart registration | OpenAPI, бриф | High | Неаутентифицированный запрос запрещён | `401`, состояние не seedится | Security / negative | Synthetic уникальный INN, отсутствует Authorization | Automated | Passed on live | `test_request_without_authorization_returns_unauthorized` | HTTP 401 | Passed в свежем retest | Сохранять как независимую smoke-проверку |
| GAP-01 | Contract | Profile exists, no process | OpenAPI vs core/product test | Conflict | Администратор перезапускает при отсутствии процесса | OpenAPI: 404; core/product: 409 | Contract gap | Не создаётся | Not automated as passing assertion | Open | — | Конфликт статусов зафиксирован | Не запускался по намеренному исключению | Согласовать единый контракт |
| GAP-02 | Authorization | Forbidden role | Бриф | Low | Пользователь без endpoint permission получает отказ | 403 | Contract gap | Нет запрещённой роли/credential | Not automated | Open | — | Требуемые test data не определены | Не запускался | Определить role mapping/credential |
| GAP-03 | Response contract | Successful response body | Confluence vs implementations vs OpenAPI | Conflict | Клиент получает успешный ответ о restart | Confluence: `OK`; implementations: empty 200; OpenAPI: schema отсутствует | Contract gap | Не создаётся | HTTP-only assertion | Open | RR-01, RR-02 | 200 проверяется без body | Не запускался из-за auth | Согласовать response schema и body |

## Актуализация источников и SocratiCode

- `update-ausn-sources.cmd`, 2026-07-24: сначала обновлён `ausn-ai`; в
  `REPOSITORIES.md` найден 21 репозиторий. Summary содержит 22 строки:
  21 репозиторий из `REPOSITORIES.md` плюс отдельно `ausn-ai`; updated — 4
  (`ausn-frontend`, `ausn-core`, `ausn-admin-dashboard`,
  `ausn-admin-backend`), up-to-date — 18, failed — `0`.
- Статус индексов SocratiCode: green.

| Проект | Incremental change | Total index |
| --- | --- | --- |
| `ausn-frontend` | 6 files / 18 new chunks | 3115 chunks |
| `ausn-core` | 22 files / 43 new chunks | 3139 chunks |
| `ausn-admin-dashboard` | 2 files / 14 new chunks | 695 chunks |
| `ausn-admin-backend` | 17 files / 49 new chunks | 311 chunks |

- Финальная проверка reviewer: watcher-ы всех четырёх проектов были
  `active` / `watched by another process`; reviewer выполнил `stop` для
  каждого. Это не доказывает постоянную неактивность: внешний процесс может
  снова auto-start watcher. Infrastructure concern остаётся открытым; владельцу
  инфраструктуры требуется исключить сторонний запуск watcher-ов.

## TDD и проверки

### RED

Команда:

```powershell
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest tests\api\test_admin_registration_restart.py --collect-only -q
```

Результат: `2 tests collected` — тесты с намеренно отсутствующей local fixture
собраны.

Команда:

```powershell
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest tests\api\test_admin_registration_restart.py -q
```

Результат: ожидаемый RED, `2 errors`: `fixture 'registration_restart_case' not found`.

### GREEN и статические проверки

Команда:

```powershell
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest tests\api\test_admin_registration_restart.py --collect-only -q
```

Результат: `10 tests collected`.

Команда:

```powershell
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m ruff check tests\api\test_admin_registration_restart.py --no-cache
```

Результат: `All checks passed!`.

Команда:

```powershell
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m ruff format tests\api\test_admin_registration_restart.py --check
```

Результат: `1 file already formatted`.

Команда:

```powershell
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m mypy tests\api\test_admin_registration_restart.py
```

Результат: `Success: no issues found in 1 source file`.

### Retest на стенде

Команда:

```powershell
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest tests\api\test_admin_registration_restart.py -q
```

Свежий post-fix retest: `1 passed, 9 errors in 1.89s`. Прошёл только
неавторизованный сценарий: `POST .../registration/restart` вернул `401`.
Девять авторизованных сценариев не начали DB setup, потому что fixture
`admin_auth_token` остановила прогон с точным сообщением:

```text
Dynamic admin auth is required: configure ADMIN_AUTH_URL,
ADMIN_AUTH_USERNAME and ADMIN_AUTH_PASSWORD for /auth/login
```

Это environment/configuration issue, не доказательство дефекта продукта и не
основание ослаблять проверки.

Команда:

```powershell
git diff --check
```

Результат: `PASS`, пустой вывод; число проверенных файлов — 2.

### Повторная проверка после исправлений review

Live pytest намеренно не повторялся без настроенного dynamic admin auth.
Выполнены следующие проверки исправленного модуля:

| Команда | Фактический результат |
| --- | --- |
| `python -m pytest tests\\api\\test_admin_registration_restart.py --collect-only -q` | `10 tests collected` |
| `python -m ruff check tests\\api\\test_admin_registration_restart.py --no-cache` | `All checks passed!` |
| `python -m ruff format tests\\api\\test_admin_registration_restart.py --check` | `1 file already formatted` |
| `python -m mypy tests\\api\\test_admin_registration_restart.py` | `Success: no issues found in 1 source file` |
| `git diff --check` | `PASS`, пустой вывод |

## Конфликты и пробелы контракта

| Измерение | Конфликт/пробел | Решение в тесте |
| --- | --- | --- |
| Profile есть, процесса нет | OpenAPI задаёт 404, а core implementation и product test — 409 | Не автоматизировано как passing assertion. |
| 403 | Нет запрещённой роли/учётных данных и endpoint-specific role | Не автоматизировано. |
| Успешное response body | Confluence указывает `OK`; обе реализации возвращают пустой 200; в OpenAPI нет response schema | Успех проверяет только HTTP 200. |

## Краткий time-log для PKAUSN-1668

Выполнен contract-first QA loop для endpoint перезапуска регистрации: созданы
локальные изолированные REST/DB автотесты, зафиксирован TDD RED, проведены
static checks и live retest. Live-валидация авторизованных сценариев ожидает
настройки `ADMIN_AUTH_URL`, `ADMIN_AUTH_USERNAME`, `ADMIN_AUTH_PASSWORD`.
Источники актуализированы без failures; индексы SocratiCode green. Для всех
четырёх проектов reviewer выполнил stop watcher-а, однако infrastructure concern
остаётся открытым: внешний процесс может снова auto-start watcher.
