# QA loop: описание ошибки BIND_PARTNER

## Источники контракта и traceability

- Основной контракт: Jira PKAUSN-1901 и связанная PKAUSN-1784; Jira используется только как доказательство происхождения требования.
- Техническое подтверждение: SocratiCode и read-only исходники `C:\work\ausn\ausn-front-module`, а также продуктовый commit `a40874424204b9380466b0bc49c8b10a084e5f1f`.
- QA-реализация: commit `26a9957` (`test(api): verify bind partner error description`) в `tests/api/test_application_listing.py`.
- Подтверждённое правило: для заявки `BIND_PARTNER` со статусом `ERROR` API возвращает в `responseInfo.errorDescription` пользовательский текст без технического префикса ФНС `TAXPAYER_UNREGISTERED:`.

## Story и тестовый дизайн

Пользовательская история: как авторизованный налогоплательщик, я получаю понятное описание ошибки привязки партнёра как в карточке заявки, так и в отфильтрованном списке заявок.

Сценарий `test_bind_partner_error_description_excludes_fns_code` создаёт управляемую заявку `BIND_PARTNER` со статусом `ERROR`, затем:

1. проверяет GET по ID: статус `200`, тип, статус и очищенный `errorDescription`;
2. запрашивает список с `type=BIND_PARTNER`, находит созданный UUID без предположения о `totalItems` и повторяет проверку текста;
3. в `finally` удаляет только созданные записи: сначала `application_history`, затем `applications` по UUID.

## Единый функциональный ledger

| id | scope | feature | source | source_confidence | user_story | expected_behavior | scenario_type | test_data и cleanup | current_coverage | status | defect_class | severity | recommended_priority | release_impact | fix | verification | residual risk | owner_next_step |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| APP-BIND-ERROR-DETAIL | application listing / GET по ID | Описание ошибки привязки партнёра | Jira PKAUSN-1901/1784 (provenance), SocratiCode, `C:\work\ausn\ausn-front-module`, commit `a408744…`, QA commit `26a9957` | primary | Авторизованный НП открывает карточку ошибочной заявки | `200`; `type=BIND_PARTNER`, `status=ERROR`, `responseInfo.errorDescription=Налогоплательщик не поставлен на учёт`, без `TAXPAYER_UNREGISTERED:` | regression | Новый UUID; строка `applications` с production-like flat request/response DTO; cleanup: `application_history` → `applications`, строго по UUID | covered | RETESTED_PASS | none | none | none | Продуктовый дефект не воспроизведён | В QA добавлена интеграционная проверка | Полный файл: 9 passed; targeted retest: 1 passed | Тест зависит от доступности API и БД стенда | qa |
| APP-BIND-ERROR-LIST | application listing / фильтр `type=BIND_PARTNER` | Описание ошибки привязки партнёра в списке | Jira PKAUSN-1901/1784 (provenance), SocratiCode, `C:\work\ausn\ausn-front-module`, commit `a408744…`, QA commit `26a9957` | primary | Авторизованный НП находит ошибочную заявку в списке | `200`; среди `content` найдена собственная UUID-заявка и её `errorDescription` очищен от кода ФНС | regression | Те же данные и cleanup; поиск по UUID не зависит от `totalItems` | covered | RETESTED_PASS | none | none | none | Продуктовый дефект не воспроизведён | В QA добавлена интеграционная проверка | Полный файл: 9 passed; targeted retest: 1 passed | `pageSize=100` предполагает попадание созданной записи в первую страницу отфильтрованного списка | qa |

## Тестовые данные и очистка

- Данные создаёт fixture `bind_partner_error_application_id`: UUID через `uuid.uuid4()`, привязанный к `authorized_application_inn` и его `taxpayer_id`.
- В `applications.request` сохраняется production-like flat DTO без Kafka `type/body` envelope.
- В `applications.response` сохраняется ровно `{"errorMessage": "TAXPAYER_UNREGISTERED: Налогоплательщик не поставлен на учёт"}`; API-ожидание содержит только внешний текст.
- Очистка работает в `finally` и ограничена UUID созданной заявки; порядок удаления безопасен для внешнего ключа.
- Персональные данные, токены, raw payload и идентификаторы стендовых пользователей в отчёт не включены.

## Quality gates: команды и фактические результаты

Использовался venv `C:\Users\qa\PycharmProjects\ausn-qa-project\.venv`.

| Команда | Фактический результат |
| --- | --- |
| `C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest tests\api\test_application_listing.py -v` | Первая попытка в sandbox: 4 failed, 5 errors из-за `httpx.ConnectError: [WinError 10013]`; повтор с разрешённым доступом к тестовому API/БД: `9 passed in 56.36s`. |
| `C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m ruff check tests\api\test_application_listing.py` | `All checks passed!` |
| `C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m ruff format tests\api\test_application_listing.py --check` | `1 file already formatted` |
| `C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m mypy tests\api\test_application_listing.py` | Первая попытка в sandbox: аварийное завершение `-1073741819` без диагностик; повтор вне sandbox: `Success: no issues found in 1 source file` (есть не влияющее на результат предупреждение о неиспользуемых секциях `mypy.ini`). |
| `C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest tests\api\test_application_listing.py::test_bind_partner_error_description_excludes_fns_code -v` | Свежий post-fix retest: `1 passed in 9.43s`. |

## Triage

- Продуктовые дефекты: не обнаружены. Mutation-проверка из Task 1 показала, что тест падает, если ожидать технический префикс; мутация восстановлена и не попала в commit.
- Падение полного pytest в sandbox классифицировано как `environment_issue`: доступ к сокету запрещён политикой изоляции (`WinError 10013`). Оно не воспроизводится при разрешённом доступе, где прошли все 9 тестов.
- Аварийное завершение mypy в sandbox также классифицировано как `environment_issue`: повтор вне sandbox завершился успешно без ошибок типов. Никаких изменений кода для маскировки этой проблемы не вносилось.

## Review и риски

- Fresh diff проверен: функциональные имена теста и Allure-story не содержат номера Jira; номер задачи используется только в traceability отчёта.
- Fixture создаёт уникальные данные и выполняет точечный cleanup; секреты и лишние артефакты не добавлены.
- Остаточный риск: интеграционные проверки требуют разрешённого сетевого доступа к тестовому API и БД; без него sandbox даёт ложные падения. Для list-проверки сохраняется небольшой риск переполнения первой страницы при существенном росте числа BIND_PARTNER-заявок.

## Краткий time-log

| Время (Asia/Barnaul) | Работа | Итог |
| --- | --- | --- |
| 14:24–14:25 | Изучены brief, схема ledger, шаблоны, Task 1 и diff `26a9957` | Контракт, данные и границы теста подтверждены |
| 14:25–14:26 | Полный pytest-файл | 9/9 passed после запуска с доступом к тестовому контуру |
| 14:26–14:27 | Ruff и mypy | Ruff зелёный; mypy зелёный вне sandbox |
| 14:27 | Fresh targeted retest | 1/1 passed |
| 14:28 | Ledger, triage и review | Отчёт подготовлен |

## Итог

Статус: `DONE_WITH_CONCERNS`.

Функциональность покрыта двумя наблюдаемыми API-путями. Остаются два concern: sandbox без разрешённого сетевого доступа даёт `WinError 10013` и не позволяет достоверно выполнить интеграционные проверки; list-сценарий проверяет только первую страницу размером 100 и при её переполнении может не найти созданную заявку.
