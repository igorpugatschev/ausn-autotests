# PKAUSN-1743 QA loop report

Дата: 2026-06-30
Режим: single-task
Итоговый статус: DONE_WITH_CONCERNS

## Контрактные источники

- Jira PKAUSN-1743: "ПП в BSS", статус `In Test`, fixVersion `1.8.0`, связана с PKAUSN-1738.
- Confluence 191366622 "Формирование ПП", версия 14: `POST /api/v1/draft-payment`, предварительные BSS-запросы, маппинг ENS/OSS, ответы `new` и `invalid`.
- Confluence 181504231 "Документация по внедрению в BSS", версия 10: контекст BSS-интеграции и авторизации.
- GitLab `example-org/projects/ausn/backend/ausn-front-gateway`, MR !83: `feature/PKAUSN-1743: Создание черновика платежного поручения для BSS интеграции`, merged в `develop` 2026-06-24.
- SocratiCode: `C:\work\ausn\ausn-front-gateway`, `C:\Users\qa\PycharmProjects\ausn-qa-project`, `C:\work\ausn\ausn-autotests` в статусе `green`.

## User story и expected behavior

Пользователь АУСН инициирует формирование платежа ЕНС/ОСС. Front-module вызывает `POST /api/v1/draft-payment`; BSS-профиль front-gateway должен получить user info, список рублёвых счетов, номер ПП, сформировать тело `POST /api/v1/doc/rur/payorders`, вернуть фронту `id/state/errors` результата BSS.

Expected behavior взят только из Jira PKAUSN-1743, Confluence 191366622, GitLab MR !83, SocratiCode и read-only анализа `C:\work\ausn\ausn-front-gateway`.

## План покрытия

- Safe live negative: проверить, что `POST /api/v1/draft-payment` без `Authorization` отклоняется с `400` до внешних BSS-вызовов.
- Opt-in live positive: создать ENS draft payment только при явном включении `AUSN_QA_ALLOW_BSS_DRAFT_CREATION=true` и наличии `BSS_GATEWAY_AUTH_TOKEN`, потому что сценарий создаёт внешний черновик ПП в BSS.
- Остальные глубокие сценарии BSS-моков сверены по продуктовым Kotlin-тестам `BssPaymentTests` в `ausn-front-gateway` и отражены в ledger.

## Loop ledger

| id | scope | feature | source | source_confidence | user_story | expected_behavior | scenario_type | test_data | current_coverage | status | defect_class | fix | verification | risk | owner_next_step |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QL-1743-01 | PKAUSN-1743 / POST `/api/v1/draft-payment` | BSS draft payment | Jira PKAUSN-1743; GitLab MR !83; `BssPaymentDelegate` | primary | Как front-module, я отправляю запрос создания черновика ПП | Без `Authorization` запрос отклоняется с `400` до BSS-вызовов | permissions | ENS payload формируется в тесте, внешних side-effect нет | missing -> covered | RETESTED_PASS | none | Добавлен `tests/api/test_bss_draft_payment.py::test_bss_draft_payment_requires_authorization` | `ruff check` passed; `ruff format --check` passed; collect-only: 2 tests; targeted pytest: 1 passed, 1 skipped | Зависит от доступности стенда `127.0.0.1:8082` | agent |
| QL-1743-02 | PKAUSN-1743 / BSS preliminary calls | BSS draft payment | Confluence 191366622; GitLab MR !83; SocratiCode `BssPaymentDelegate` | primary | Как пользователь, я создаю черновик ПП при одном счёте | Backend вызывает `user/info`, `accounts/list?currCode=810`, `docNumber`, затем `POST /doc/rur/payorders` | positive | Нужен валидный BSS token; тест gated env-переменными | covered_by_product_tests; pytest opt-in | DONE_WITH_CONCERNS | none | Добавлен opt-in test с `AUSN_QA_ALLOW_BSS_DRAFT_CREATION` | Targeted pytest: skipped без `AUSN_QA_ALLOW_BSS_DRAFT_CREATION=true` и `BSS_GATEWAY_AUTH_TOKEN` | Создаёт внешний черновик ПП в BSS | human |
| QL-1743-03 | PKAUSN-1743 / multiple accounts | BSS account selection | Confluence comments 195789477, 195789479; GitLab MR !83 | primary | Как пользователь с несколькими счетами, я должен выбрать счёт | Если счетов несколько и `accountNumber` не задан, backend возвращает список счетов/конфликт для выбора | boundary | Требуется контролируемый BSS token с несколькими счетами | covered_by_product_tests | DONE_WITH_CONCERNS | none | QA live-тест не добавлен: нет детерминированных тестовых данных стенда | Product test: `should throw MultipleAccountException when several accounts returned` | Нужен выделенный BSS test user | qa |
| QL-1743-04 | PKAUSN-1743 / ENS mapping | BSS draft payment mapping | Confluence 191366622; DTO `BssDraftPaymentRequest`; SocratiCode `BssPaymentMapper` | conflict | Как backend, я мапплю ENS-реквизиты в BSS payload | Для ENS `taxDocNumber` должен браться из `ensRequisite.field108` | regression | Read-only source review | product_test_conflict | DONE_WITH_CONCERNS | contract_conflict | QA-код не менял продукт; риск вынесен в отчёт | `BssPaymentMapper.toEnsPayment` ставит `docNumber`, продуктовый тест ожидает `987654321` | Требуется решение dev/аналитика или bug report | dev |
| QL-1743-05 | PKAUSN-1743 / OSS mapping | BSS draft payment mapping | Confluence 191366622; GitLab MR !83; `BssPaymentTests` | primary | Как backend, я мапплю OSS-реквизиты в BSS payload | OSS `taxDocNumber` берётся из `ossRequisite.field108DocumentNumber`, payer/receiver заполняются по account/user info | regression | Product WireMock tests | covered_by_product_tests | DONE_WITH_CONCERNS | none | Новые pytest live checks ограничены safe/opt-in сценариями | Product test: `should create OSS draft payment successfully` | Live-positive без BSS token не запускался | qa |
| QL-1743-06 | PKAUSN-1743 / BSS invalid/errors | BSS draft payment response | Confluence 191366622; GitLab MR !83 | primary | Как фронт, я получаю state/errors от BSS | `state=invalid` и `errors` возвращаются фронту для отображения ошибки | negative | Product WireMock tests; opt-in pytest валидирует форму ответа | covered_by_product_tests | DONE_WITH_CONCERNS | none | В pytest добавлена Pydantic-модель response shape для opt-in сценария | Product test: `should map BSS validation errors`; live response shape не запускался из-за отсутствия BSS-токена | Live invalid зависит от BSS данных | qa |
| QL-1743-07 | PKAUSN-1743 / BSS 4xx/5xx | BSS error propagation | Jira criteria; GitLab MR !83 | primary | Как фронт, я должен получить понятную ошибку BSS | BSS 4xx пробрасывается, BSS 5xx логируется/маппится | negative | Product WireMock tests | covered_by_product_tests | DONE_WITH_CONCERNS | none | Pytest live-тесты не делают небезопасные BSS fault injections | Product tests: 4xx passthrough, 5xx logging | Live fault injection недоступен без контролируемого BSS | qa |

## Изменённые QA-артефакты

- `tests/api/test_bss_draft_payment.py` - новые pytest-проверки `POST /api/v1/draft-payment` для BSS.
- `docs/reports/pkausn-1743-qa-loop-report.md` - loop ledger и отчёт QA loop.

## Ограничения

- `C:\work\ausn` актуализирован с ограничениями: ранее штатный update показал 31 repo up-to-date, 2 updated, 3 failed (`ausn-admin-backend`, `ausn-admin-bff`, `documentation`). Проектные изменения в `C:\work\ausn` не выполнялись.
- Jira dev-panel через Atlassian вернул HTTP 500; GitLab MCP отдельно подтвердил MR !83 как источник реализации.
- Positive live test по умолчанию skipped: создание ПП в BSS является внешним side-effect и требует отдельного approval/токена.
- Найден контрактный конфликт: Confluence/DTO требуют ENS `taxDocNumber = ensRequisite.field108`, текущая реализация `BssPaymentMapper.toEnsPayment` ставит `docNumber`, а продуктовый Kotlin-тест закрепляет это поведение. Внешний комментарий в Jira/GitLab не оставлялся без approval.

## Краткий отчёт для журнала времени

PKAUSN-1743: изучены Jira/Confluence/GitLab/SocratiCode источники по созданию черновика ПП в BSS, проверены актуальность индексов и существующее покрытие, создан loop ledger, добавлены pytest-проверки для `POST /api/v1/draft-payment`: safe negative без `Authorization` и opt-in positive для ENS draft creation. Выполнены `ruff check`, `ruff format --check`, `pytest --collect-only`, targeted pytest: 1 passed, 1 skipped. Выполнить live-positive без отдельного approval нельзя, так как он создаёт внешний черновик ПП в BSS. Итог: DONE_WITH_CONCERNS; ключевой риск - конфликт ENS `taxDocNumber` между Confluence/DTO и текущей реализацией.