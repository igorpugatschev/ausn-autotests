# Regression audit релиза 1.9.0

Дата повторного аудита: 2026-07-22

Граница релиза: `https://jira.example.internal/projects/PKAUSN/versions/12000`

JQL: `project = PKAUSN AND status = Done AND fixVersion = "12000" ORDER BY key ASC`

Объём: 44 задачи в статусе Done. Jira используется только как traceability; expected behavior подтверждался Confluence, OpenAPI, GitLab, исходниками и продуктовыми тестами. UI-only задачи вынесены в ручной scope и не влияют на оценку готовности REST/Kafka/DB-автоматизации.

## Preflight и проверки

- `check-mcp-health.cmd` сообщил недоступность TCP/HTTP probes remote MCP, однако Jira MCP фактически вернул полный набор из 44 задач и их карточки. Во время аудита в `Done` последовательно перешли PKAUSN-1821, PKAUSN-1878, PKAUSN-1227 и PKAUSN-1884; они включены в матрицу.
- Индексы SocratiCode QA, зеркала, core, front-module, categorizer и dbo-integration имеют статус `green`; watcher-ы остановлены.
- Исходная рабочая копия была занята другой веткой, поэтому изменения выполнены в чистом worktree `C:\tmp\ausn-qa-release-1.9-audit`, ветка `codex/release-1.9-coverage-audit`.
- Targeted API: проверки Instant/UTC и FAQ — `3 passed`.
- Product regression gate unit suite — `26 passed`.
- Daily statistics DB retest — `2 passed, 1 skipped`; opt-in email E2E не повторялся без нового external-write approval. Первый запуск из worktree был `ENVIRONMENT/TEST_CONFIGURATION` (`no password supplied`), повтор из QA-директории с локальной `.env` прошёл.
- Notifications API: `24 passed, 1 skipped, 3 failed`; три SLA-failure 1.59–2.13 с при корректных ответах, повтор `3 passed` — timing-dependent `FLAKY/ENVIRONMENT`.
- Operations/markup API: `37 passed, 2 skipped, 1 failed`; повтор SLA `<1000ms` снова упал (3.43 с при HTTP 200) — воспроизводимый performance finding.
- Encoding gate падает на существующей политике кириллицы в decorators трёх файлов; проверенные Kafka `paymentPurpose` сохранены корректным UTF-8, mojibake отсутствует.

## Итоговая матрица покрытия

| Jira | Функционал | Тип | Источник контракта | Статус покрытия | Pytest evidence / результат | Ручная проверка UI | Итог |
|---|---|---|---|---|---|---|---|
| PKAUSN-754 | UTC/Instant операций и уведомлений | mixed | Jira + front-module source/product tests | PARTIAL | `test_uc05_messages.py`, `test_uc08_markup_edit.py`: timezone-aware поля, live PASS; нет controlled DB/Kafka проверки fallback и TZ-boundaries | Разные browser timezone, старые операции, уведомления, граница даты | DONE_WITH_CONCERNS |
| PKAUSN-775 | Retry ошибок ФНС | backend/integration | Jira + core migration/service | PARTIAL | `test_message_request_retry_state.py`; нет безопасного FNS fault injection/job trigger | — | BLOCKED |
| PKAUSN-1227 | Поле суммы начисления: placeholder/валидация нуля | UI-only | Jira/PNG, ручной UI scope | MANUAL_UI_ONLY | — | Пустое поле, явный `0`, ненулевое значение, подсветка и запрет отправки | MANUAL_TEST_REQUIRED |
| PKAUSN-1629 | Главная незарегистрированного НП | UI-only | Jira + Figma | MANUAL_UI_ONLY | — | Desktop/mobile, тексты, блоки, переходы, регрессия зарегистрированного НП | MANUAL_TEST_REQUIRED |
| PKAUSN-1688 | Responsive-кнопка onboarding | UI-only | Jira/WMV, ручной UI scope | MANUAL_UI_ONLY | — | НДФЛ, ширины/zoom, overlap и viewport | MANUAL_TEST_REQUIRED |
| PKAUSN-1769 | Tooling operations request | backend/Kafka | Jira + Kafka contract | COVERED | `test_tooling_controller.py`: exact body/correlation; прежний live PASS | — | RETESTED_PASS |
| PKAUSN-1776 | Bind-flow core → front-module | backend/Kafka | Confluence 195789198 v28 | FAILED/PARTIAL | `test_front_taxpayer_binding_state.py`; прежний live 4/4 RED по envelope/history/fns_app_id | — | BLOCKED |
| PKAUSN-1777 | Обновление taxpayers/bank roles | backend/Kafka | Confluence 195789196 | COVERED_WITH_CONCERN | `test_front_taxpayer_binding_state.py`, `test_taxpayer_bank_roles.py` | — | DONE_WITH_CONCERNS |
| PKAUSN-1792 | BANK_COMMISSION, счёт 47422 | categorizer | DB rules + source | COVERED | `test_bank_commission_outgoing_4_7_1.py` | — | RETESTED_PASS |
| PKAUSN-1793 | 4.1.1, латинская `c` | categorizer | DB rules + source | COVERED | `test_outgoing_goods_services_4_1_1.py`; UTF-8 подтверждён | — | RETESTED_PASS |
| PKAUSN-1799 | Расширение 4.1.1 | categorizer | DB rules + source | COVERED | тот же файл: prefixes/markers/near-miss/priority | — | RETESTED_PASS |
| PKAUSN-1804 | Валидация телефона | UI-only | Jira, ручной UI scope | MANUAL_UI_ONLY | — | Валидные форматы, paste, длины, буквы, иностранный номер | MANUAL_TEST_REQUIRED |
| PKAUSN-1817 | Mobile layout/pagination | UI-only | Jira/PNG, ручной UI scope | MANUAL_UI_ONLY | — | iPhone SE/соседние ширины/landscape; в Jira есть старый negative QA finding без post-fix evidence | MANUAL_TEST_REQUIRED |
| PKAUSN-1818 | `GET /auth.stage` | backend/API | front-module `AuthResponse`/`LandingStage` + product tests | COVERED | `test_landing_stage.py` | — | RETESTED_PASS |
| PKAUSN-1819 | Расчёт landing stage | backend/API | Jira + source | COVERED | `test_landing_stage.py` priorities/latest/fallback | — | RETESTED_PASS |
| PKAUSN-1820 | `GET /application?type=` | backend/API | Jira + OpenAPI | COVERED | `test_application_listing.py` | — | RETESTED_PASS |
| PKAUSN-1821 | Новая версия landing: загрузка stage/applications | mixed | OpenAPI + front-module/frontend source + связанные 1818/1819/1820 | BACKEND_COVERED_UI_MANUAL | `test_landing_stage.py`, `test_application_listing.py`: enum, приоритеты и фильтр `type` | Загрузка без уведомлений, скрытие пустых блоков, отсутствие клиентского расчёта stage, desktop/mobile | MANUAL_TEST_REQUIRED |
| PKAUSN-1822 | Шаги и формы landing | mixed | Jira + Figma + 1818/1819/1820 | BACKEND_COVERED_UI_MANUAL | Backend покрыт связанными pytest | Матрица START/PROCESSING/SUCCESS/REGISTERED, формы, errors, repeat submit | MANUAL_TEST_REQUIRED |
| PKAUSN-1823 | PIT filter одной датой | backend/API | Jira + OpenAPI | COVERED | `test_pit_report_date_filtering.py` | — | RETESTED_PASS |
| PKAUSN-1827 | Дата отвязки банка | UI-only | Jira, ручной UI scope | MANUAL_UI_ONLY | — | Роли EX/BANK/BOUND/AUSN_FULL, date/no-date formatting | MANUAL_TEST_REQUIRED |
| PKAUSN-1830 | Кнопки «Ещё»/«Меню» | UI-only | Jira/PNG, ручной UI scope | MANUAL_UI_ONLY | — | 760×760/mobile/zoom, alignment, focus/hit-area | MANUAL_TEST_REQUIRED |
| PKAUSN-1835 | Duplicate registration error | backend/Kafka | Jira + Kafka contract | COVERED | `test_duplicate_registration_error.py` | — | RETESTED_PASS |
| PKAUSN-1851 | Операции вне периода АУСН, front-module | backend/Kafka | Jira + source | COVERED | `test_operation_ausn_period.py`, 14 сценариев | — | RETESTED_PASS |
| PKAUSN-1855 | Блок регистрации после CANCELLED | UI-only | Jira + mock/PNG | MANUAL_UI_ONLY | — | Latest application matrix: absent/ERROR/CANCELLED/PROCESSING/SUCCESS | MANUAL_TEST_REQUIRED |
| PKAUSN-1857 | `unregistrationDate` | backend/API | Jira + OpenAPI/source | COVERED | `test_unregistration_date_history.py` | — | RETESTED_PASS |
| PKAUSN-1858 | Форма/уведомление снятия | mixed | Jira + 1857 contract | BACKEND_COVERED_UI_MANUAL | Backend `requestInfo.unregistrationDate` покрыт | RESTRICTIONS_VIOLATION note, history date, legacy/invalid values | MANUAL_TEST_REQUIRED |
| PKAUSN-1860 | Status model unbind | backend/Kafka/DB | Jira + core product tests | PARTIAL | pytest проверяет запуск/count, но не correlated SUCCESS → process COMPLETED + profile/application states | — | BLOCKED |
| PKAUSN-1862 | Кнопка «Как отвязать партнёра» | UI-only | Jira, ручной UI scope | MANUAL_UI_ONLY | — | Роли × unboundDate/unbindPartnerInfo, transition/flicker | MANUAL_TEST_REQUIRED |
| PKAUSN-1863 | Daily refresh активных клиентов | integration | Jira + dbo source/product tests | PARTIAL | `test_active_taxpayer_resynchronization.py` + product gate; реальный repeat publish в Faktura/core не доказан | — | DONE_WITH_CONCERNS |
| PKAUSN-1864 | Замечания по landing/toast | mixed | Jira + API message contract | PARTIAL | Generic backend error tests есть, exact duplicate possibility message не доказан | Тексты без «ё», duplicate request toast, 4xx/5xx/no-message/long message | MANUAL_TEST_REQUIRED |
| PKAUSN-1865 | Tooltip формы снятия | UI-only | Jira/PNG, ручной UI scope | MANUAL_UI_ONLY | — | Reason/date matrix, location, exact text, keyboard/mobile | MANUAL_TEST_REQUIRED |
| PKAUSN-1866 | `foreignComputation` | categorizer | DB rules + source | COVERED | `test_foreign_currency_markup.py`, 7 rules × value/null | — | RETESTED_PASS |
| PKAUSN-1867 | FX amount в acquiring split | categorizer | DB rules + source | COVERED | `test_foreign_currency_markup.py`, split/guards/rounding | — | RETESTED_PASS |
| PKAUSN-1877 | FX rule Хлынова | categorizer | DB rules + source | COVERED | `test_currency_exchange_incoming_outgoing_non_taxable_4_15_1.py`; UTF-8 подтверждён | — | RETESTED_PASS |
| PKAUSN-1878 | Landing: toast вместо success modal | UI-only | frontend source (`Message.success`) + Jira traceability | MANUAL_UI_ONLY | — | Для possibility/registration: modal отсутствует, toast ровно «Уведомление успешно отправлено», повторная отправка и error path | MANUAL_TEST_REQUIRED |
| PKAUSN-1882 | Acquiring ГПБ account 30233 | categorizer | DB rules + source | COVERED | `test_acquiring_incoming_4_4_1_fns.py` | — | RETESTED_PASS |
| PKAUSN-1883 | Acquiring marker «по договору» | categorizer | DB rules + source | COVERED | тот же файл, exact code/amount/fallback | — | RETESTED_PASS |
| PKAUSN-1884 | Ежедневная статистика: DB/job/email | backend/DB/integration | core migration/entity/services/jobs + product `DailyStatisticsJobTest` | COVERED_WITH_CONCERN | `test_daily_statistics_report_persistence.py`: свежий `2 passed, 1 skipped`; предыдущий approved E2E: HTTP 200, 4/4 `SENT`, письмо с 4 XLSX | — | DONE_WITH_CONCERNS |
| PKAUSN-1888 | Фильтр счетов физлица Faktura | integration | Jira + dbo product tests | COVERED_WITH_CONCERN | product gate дополнен `IndividualAccountNumberClassifierTest` и `FakturaOperationMappingTest`; unit `26 passed`; opt-in Gradle не запускался | — | DONE_WITH_CONCERNS |
| PKAUSN-1889 | SBP reward GPB | categorizer | DB rules + source | COVERED | `test_sbp_processing_reward_outgoing_gpb.py`; UTF-8 подтверждён | — | RETESTED_PASS |
| PKAUSN-1891 | Barrier периода АУСН core/dbo | backend/Kafka | Jira + core/dbo source/product tests | PARTIAL | Front barrier покрыт; отдельного pytest core/dbo publish/store barrier нет | — | BLOCKED |
| PKAUSN-1892 | `taxDocDate` ISO/null | backend/API | OpenAPI + source | COVERED | `test_uc07_operations.py`; invalid values opt-in, прежний 2/2 PASS | — | RETESTED_PASS |
| PKAUSN-1894 | FAQ о пересчёте налога | backend/API | migration V108 + product integration test | COVERED | стабильный UUID + точное равенство изменённого абзаца, live PASS | — | RETESTED_PASS |
| PKAUSN-1895 | Локальное отображение Instant | mixed | Jira + front contract | BACKEND_COVERED_UI_MANUAL | `receivedAt`/`updatedDate` timezone-aware assertions, live PASS; request `timeZone` не покрыт controlled fixture | Несколько IANA TZ, midnight/DST, list/detail consistency | MANUAL_TEST_REQUIRED |

## Обязательный ручной UI scope

Автоматизация UI, Playwright и Selenium не применялись: стендовый UI работает через iframe. UI-only задачи классифицированы как `MANUAL_TEST_REQUIRED`, а не как блокеры REST/Kafka/DB-автоматизации. Результат и возможная блокировка релиза по ним определяются только после ручного прогона. Особый риск для ручной проверки: PKAUSN-1817 содержит старый комментарий QA о сохранявшемся дефекте пагинации, но не содержит последующего подтверждения.

## Сводка

- Всего Done-задач: **44**.
- Автоматизируемые требования с конкретным pytest/product-gate evidence: **26**, часть с остаточными рисками.
- Блокеры REST/Kafka/DB-готовности: **PKAUSN-775, 1776, 1860, 1891**; частичные gaps: **754, 1863, 1864, 1895**.
- UI-only: **11**; mixed: **6**. Подтверждённого ручного post-fix evidence нет.
- Новое покрытие текущего flow: Instant assertions для notifications/operation, exact FAQ text, product-regression selectors для individual-account filtering.
- Обнаруженные runtime findings: воспроизводимое превышение SLA списка операций; timing-dependent SLA уведомлений; прежние 4/4 contract failures bind-flow.

## Оценка готовности REST/Kafka/DB-автоматизации

**BLOCKED.** UI-only scope не учитывается в этом verdict. REST/Kafka/DB-набор пока не готов из-за подтверждённых автоматизируемых gaps и contract failures. До `READY` необходимо:

1. устранить или согласовать contract failures PKAUSN-1776 и выполнить свежий retest;
2. закрыть E2E gaps PKAUSN-775, 1860 и 1891 управляемыми test data/fault/job fixtures;
3. triage воспроизводимого SLA списка операций;
4. запустить opt-in Gradle product regression для расширенного DBO gate и релевантные Kafka/live suites.

Готовность UI и релиза в целом этим verdict не определяется: для 11 UI-only задач и UI-частей mixed-задач нужен отдельный ручной результат.

## Запись для журнала учёта времени

Релиз 1.9.0: выполнен аудит 44 Done-задач с фокусом на REST/API/Kafka/integration/DB pytest-покрытие; UI-only задачи отделены в ручной scope и не влияют на automation verdict. Актуализирована матрица, добавлены Instant/адресная FAQ assertions и DBO product-regression selectors, выполнены targeted pytest и unit gates. Готовность REST/Kafka/DB: BLOCKED из-за bind-flow contract failures, незакрытых E2E gaps и performance finding; UI требует отдельного ручного решения.
