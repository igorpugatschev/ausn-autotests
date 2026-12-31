# Отчёт QA loop: PKAUSN-1777

Дата: 2026-07-16

Режим: `$ausn-qa-loop`, `single-task`

Ветка: `codex/pkausn-1777-taxpayers-update`

## Результат

- Статус: `DONE` по подтверждённому контракту; отдельно зафиксирован один неописанный edge-case вне passing scope.
- Реализованы 16 regression-cases: 6 Kafka/DB cases для bind и taxpayer reports, 10 API/DB cases для auth и матрицы ролей.
- Стендовые Kafka/DB и API/DB проверки выполнены после approval: 16/16 cases PASS.
- В ledger все реализованные сценарии переведены в статус `RETESTED_PASS`.
- Источники ПК АУСН актуализированы; изменившиеся репозитории проиндексированы в SocratiCode, watcher-ы остановлены.
- Изменения продуктового кода и комментарии в Jira/GitLab не выполнялись; release git-flow отражается отдельно после завершения push.

## Актуализация источников и индексов

- `scripts/check-mcp-health.cmd`: после повторного запуска с разрешённым сетевым доступом обязательные remote MCP и локальные wrapper-ы доступны.
- `scripts/update-ausn-sources.cmd`: проверены 22 репозитория, 3 обновлены (`ausn-categorizer`, `ausn-dbo-integration`, `ausn-front-module`), 19 уже были актуальны, ошибок нет.
- SocratiCode обновлён для трёх изменившихся проектов:
  - `C:\work\ausn\ausn-categorizer`: итоговый статус `green`, 944 chunks;
  - `C:\work\ausn\ausn-dbo-integration`: итоговый статус `green`, 276 chunks;
  - `C:\work\ausn\ausn-front-module`: итоговый статус `green`, 1283 chunks.
- Дополнительно подтверждены `green`-индексы `C:\work\ausn\ausn-core` (3031 chunks), `C:\work\ausn\ausn-autotests` и QA-проекта. После обращений watcher-ы остановлены.

## Иерархия источников контракта

Первичные источники:

1. Реализация и конфигурация в read-only исходниках `C:\work\ausn\ausn-front-module` и `C:\work\ausn\ausn-core`, подтверждённые GitLab front-module MR `!437` (squash `86701fdf682b5f8d8a12ab9e95f5b055a0efc807`, merge `f45ba1337b0005ef965fc4b666afd3dab4aebfd3`), связанными MR front-module `!434` и core `!596`.
2. Jira PKAUSN-1777 — «Новая логика обновления taxpayers», статус `Done`, Jira QA notes от 14.07.2026; для связанного bind-flow — Jira PKAUSN-1776.
3. Jira attachment `Кейсы на регресс 1777.xlsx` с четырьмя обязательными regression-cases.

Вторичные источники: Confluence page `195789196`, версия 6, и связанная page `195789198`, версия 28. При расхождении вторичной документации с source и Jira применяется подтверждённый первичный контракт.

## Трассировка реализованных сценариев

Четыре cases из Jira attachment отображены один к одному:

| Jira attachment case | Pytest-сценарий | Cases |
| --- | --- | ---: |
| Успешный bind | `test_completed_bind_updates_bind_date_and_preserves_binding_state` | 1 |
| Ошибочный bind | `test_failed_bind_preserves_taxpayer_binding_state` | 1 |
| Обычный report для существующего taxpayer | `test_registered_taxpayer_report_preserves_existing_binding_state[ordinary]` | 1 |
| Обычный report для нового taxpayer | `test_registered_taxpayer_report_creates_neutral_taxpayer[ordinary]` | 1 |

Расширения по Jira QA notes и source:

| Extension | Pytest-сценарий | Cases |
| --- | --- | ---: |
| Chunked parity для существующего и нового taxpayer | два варианта `[chunked]` в report-тестах | 2 |
| Auth нового taxpayer со счетами | `test_accounts_auth_creates_neutral_guest_and_saves_bank_phone` | 1 |
| Auth существующего taxpayer | `test_accounts_auth_updates_bank_phone_without_changing_binding_state` | 1 |
| Матрица ролей по binding-state и taxpayer status | `test_role_is_derived_from_binding_state` | 8 |
| **Итого** |  | **16** |

## Подтверждённые инварианты

- Обычный и chunked `REGISTERED_TAXPAYERS_REPORT` обновляют только `status` и `will_be_in_ausn_start_date`, не меняя binding-поля.
- Новый taxpayer из отчёта создаётся с пустыми `bind_date`/`unbind_date` и ложными признаками клиента банка.
- `accounts[]`/`accountsNumber` из auth-токена не являются подтверждением привязки; новый taxpayer остаётся `GUEST`.
- Auth существующего taxpayer обновляет `bank_phone`, не меняя binding-state.
- Успешный bind заполняет `bind_date`, выставляет `was_client_of_this_partner=false` и не очищает `unbind_date`.
- Результат bind со статусом `FAILED` не меняет taxpayer; inbox фиксирует ошибочный результат обработки.
- Роль вычисляется source-реализацией из binding-state, legacy-признаков и `taxpayers.status`; восемь подтверждённых комбинаций вынесены в параметризованный API-тест.

## Documentation drift

Четыре ранее зафиксированных расхождения не блокируют test-design и реализацию, потому что относятся к вторичной документации:

1. Confluence использует имена топиков `ausn.bind-partner.in/out`, а Jira QA notes, конфигурация и source — `ausn.bind-partner-in/out`.
2. Confluence неоднозначно описывает `RESULT` без inbox и порядок `RESULT → REQUEST`; source создаёт synthetic request/application.
3. Confluence утверждает, что существующий taxpayer при auth не обновляется; source обновляет `bank_phone`, не меняя binding-state.
4. В связанных материалах встречается `IN_PROGRESS`, тогда как source использует application status `PROCESSING`.

Классификация всех четырёх пунктов: `documentation_drift`, не `contract_conflict`. Единственный остаточный риск: Jira и Confluence не задают поведение для unbound-состояния в сочетании с taxpayer statuses `WAS_IN_AUSN`/`WILL_BE_IN_AUSN`; такие комбинации не закреплены в текущей 8-case матрице до уточнения контракта.

## Loop ledger

| id | scope | source | expected_behavior | cases | current_coverage | status | defect_class | verification | residual_contract_risk | owner_next_step |
| --- | --- | --- | --- | ---: | --- | --- | --- | --- | --- | --- |
| QL-1777-01 | `BIND_PARTNER_RESULT COMPLETED` | Jira attachment + Jira QA notes + source | Обновить `bind_date`, сохранить `unbind_date`, сбросить `was_client_of_this_partner`, завершить inbox успешно | 1 | implemented | RETESTED_PASS | none | Kafka/DB targeted run PASS | none | none |
| QL-1777-02 | `BIND_PARTNER_RESULT FAILED` | Jira attachment + Jira QA notes + source | Не менять taxpayer; сохранить ошибочный результат в inbox | 1 | implemented | RETESTED_PASS | none | Kafka/DB targeted run PASS | none | none |
| QL-1777-03 | Ordinary report / existing taxpayer | Jira attachment + Jira QA notes + source | Обновить налоговый статус и дату начала без изменения binding-state | 1 | implemented | RETESTED_PASS | none | Kafka/DB targeted run PASS | none | none |
| QL-1777-04 | Ordinary report / new taxpayer | Jira attachment + Jira QA notes + source | Создать taxpayer с нейтральным binding-state | 1 | implemented | RETESTED_PASS | none | Kafka/DB targeted run PASS | none | none |
| QL-1777-05 | Chunked report parity | Jira QA notes + source | Повторить ordinary-report инварианты для existing и new taxpayer | 2 | implemented | RETESTED_PASS | none | Kafka/DB targeted run PASS | none | none |
| QL-1777-06 | Auth / new taxpayer with accounts | Jira QA notes + source | Создать нейтрального taxpayer, сохранить `bank_phone`, вернуть `GUEST` | 1 | implemented | RETESTED_PASS | none | API/DB targeted run PASS | none | none |
| QL-1777-07 | Auth / existing taxpayer | Jira QA notes + source | Обновить `bank_phone`, не менять binding-state, вернуть роль по source | 1 | implemented | RETESTED_PASS | documentation_drift | API/DB targeted run PASS | none | none |
| QL-1777-08 | Role matrix | Jira QA notes + source | Вернуть source-роли для 8 подтверждённых комбинаций | 8 | implemented | RETESTED_PASS | none | API/DB targeted run PASS | Unbound + `WAS_IN_AUSN`/`WILL_BE_IN_AUSN` не специфицированы | Уточнить контракт перед добавлением passing cases |

## Файлы и коммиты

- `fabf289 docs: add PKAUSN-1777 QA loop ledger` — первоначальный ledger.
- `cc4d5b1 test: cover taxpayer binding state updates` — 6 Kafka/DB cases; уточнения fixtures внесены в `2741fbf` и `1f72379`.
- `eb11cbd test: cover taxpayer bank roles` — 10 API/DB cases.
- `f3399f1 docs: update PKAUSN-1777 QA loop ledger` — marker `pkausn_1777` и отчёт.
- `b352076`, `1538e63` — post-fix retest: прямой вызов front-module с профилем `with_accounts` на стендовом endpoint `8082`.
- Изменённые файлы branch: `pytest.ini`, `docs/reports/pkausn-1777-qa-loop-report.md`, `tests/kafka/test_front_taxpayer_binding_state.py`, `tests/api/test_taxpayer_bank_roles.py`.

## Выполненные проверки

- `ruff check tests/kafka/test_front_taxpayer_binding_state.py tests/api/test_taxpayer_bank_roles.py` — PASS.
- `ruff format --check tests/kafka/test_front_taxpayer_binding_state.py tests/api/test_taxpayer_bank_roles.py` — PASS.
- `mypy tests/kafka/test_front_taxpayer_binding_state.py tests/api/test_taxpayer_bank_roles.py` — PASS, `Success: no issues found in 2 source files`.
- `pytest --collect-only -m pkausn_1777 -q -p no:cacheprovider` — PASS, 16 selected: 6 Kafka + 10 API.
- `git diff --check` — PASS, exit code 0.
- Targeted encoding для `pytest.ini` и этого отчёта — PASS; прежние repository-wide encoding findings вне ownership и scope не изменялись.
- Targeted secret scan для `pytest.ini` и этого отчёта — PASS, совпадений нет.
- Kafka/DB: `tests/kafka/test_front_taxpayer_binding_state.py -m pkausn_1777` — PASS, 6/6 за 64.14 s.
- API/DB после post-fix: `tests/api/test_taxpayer_bank_roles.py -m pkausn_1777` — PASS, 10/10 за 77.71 s.
- Cleanup-check по уникальным phone-sentinel — `LEFTOVER_SENTINEL_ROWS []`.

## Post-fix retest

- Первый API-run через gateway `:8001` дал 10 ответов `401`: gateway требует `Authorization` и подменяет тестовый `X-Client-Data` своим пользовательским контекстом.
- Прямой вызов обычного front-module `:8081` подтвердил HTTP 200 и тестовый ИНН, но не обновлял `bank_phone`, поскольку там не активен профиль `with_accounts`.
- По deployment-конфигурации `C:\work\ausn\ci-cd\ansible\playbooks\ausn-test.yml` accounts-based front-module работает на `:8082`; тестовый клиент переключён на `settings.skb_url`.
- Классификация: `test_bug`, не дефект продукта. Минимальный post-fix тест — 1/1 PASS; полный API/DB retest — 10/10 PASS.

## Остаточный риск

Контракт для unbound + `WAS_IN_AUSN`/`WILL_BE_IN_AUSN` не задан первичными источниками. Эти комбинации намеренно не объявлены passing behavior; это не блокирует подтверждённые 16 regression-cases.

## Текст для журнала времени

Выполнен contract-first QA loop по PKAUSN-1777: актуализированы 22 репозитория ПК АУСН (3 обновлены), обновлены и проверены индексы SocratiCode, остановлены watcher-ы; изучены исходники, Jira/QA notes и attachment, GitLab MR, вторично сверена Confluence. Реализованы и проверены на стенде 16 regression-cases: четыре attachment-case, chunked parity, auth нового и существующего taxpayer и 8-case role matrix. Kafka/DB — 6/6 PASS, API/DB после исправления тестового endpoint — 10/10 PASS; тестовые данные очищены. Четыре расхождения Confluence классифицированы как documentation drift; отдельно отмечены неописанные unbound + WAS/WILL комбинации.
