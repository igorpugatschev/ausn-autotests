# PKAUSN-1861: loop-отчёт QA

Дата: 2026-07-24
Статус: `DONE_WITH_CONCERNS` — контрактный тест реализован, но live-прогон заблокирован конфигурацией доступа к стендовой БД.

## Источники контракта

- Jira PKAUSN-1861 — восстановление регистрации без повторного `REGISTRATION_POST`.
- Confluence `179962018`, версия 25 — селекторы `processId`/`inn`/`documentId`, необязательный `registrationId` и ожидаемые HTTP-коды.
- GitLab MR `ausn-core!608`, content commit `e8f11070` (merge commit `47c4dd75`).
- Исходники `C:\work\ausn\ausn-core`: `ForceRegistrationStatusRequest`, `RegistrationStatusToolingService`, `RegistrationStatusPreparationService`, `RegistrationStatusRequestService`, `ToolingControllerTest`.
- Миграции БД: `V06`, `V15`, `V24_1`, `V55`, `V74`, `V87`.

## Реализованное покрытие

Новый модуль `tests/tooling/test_force_registration_status_request.py` содержит:

- Pydantic-модели полного success-ответа и `ToolingApiError`;
- function-scoped SQL fixture с уникальными 12-значными INN и UUID;
- параметризованную матрицу приоритетов `registrationId`: явный request → сохранённый процесс → `documentId`;
- запуск каждого success-варианта каждым одиночным селектором: `processId`, `inn`, `documentId`;
- DB-проверки статуса/этапа процесса, очистки `refusal_to_accept` и `success_violations`, единственного `REGISTRATION_STATUS_GET/IN_PROGRESS`, JSON-параметра и равенства `messageId == message_requests.id`;
- проверку отсутствия `REGISTRATION_POST` для коррелированного `registrationId`;
- негативные сценарии 400 (пустой request, несовпадающий INN), 404 (неизвестный `processId`) и 409 (`COMPLETED`, `REJECT`, чужой `registrationId`, явный ID, отличный от уже сохранённого у выбранного процесса);
- для каждого fixture-dependent 400/409 — полный snapshot всех fixture-процессов до/после, неизменность коррелированных `message_requests` и отдельная неизменность числа `REGISTRATION_POST`.

Fixture выполняет targeted cleanup в `finally`, включая сбой после первого `INSERT`, и удаляет только собственные артефакты в порядке `message_requests` → `process_history` → `registration_process` → `profiles`.

## Тестовые данные

Fixture создаёт профиль и `registration_process` с начальным `ERROR` / `REGISTRATION_STATUS_RECEIVED`, непустыми `refusal_to_accept` и `success_violations`. Для конфликтного случая создаётся второй изолированный процесс с тем же запрошенным `registrationId`. Все INN, `documentId` и `registrationId` генерируются для одного запуска и не пересекаются с данными стенда.

## Ledger сценариев

| Группа | Контракт | Реализация | Фактический live-результат |
| --- | --- | --- | --- |
| Success | Три селектора × request/stored/document priority; `200` и DB side effects | Реализовано | Не выполнен: БД недоступна без пароля |
| 400 | Нет селектора; mismatch `inn` | Реализовано | Не подтверждён: RED-прогон исчерпал timeout при запросах к стенду |
| 404 | Неизвестный `processId` | Реализовано | Не подтверждён: RED-прогон исчерпал timeout при запросе к стенду |
| 409 | `COMPLETED`, `REJECT`, чужой `registrationId`, explicit ID отличается от сохранённого | Реализовано | Не выполнен: БД недоступна без пароля |

## RED → GREEN → retest

1. RED: до реализации fixture запущен:

   ```powershell
   C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest tests\tooling\test_force_registration_status_request.py -v
   ```

   До fixture было собрано 15 сценариев. Девять success-сценариев и DB-зависимые negative-сценарии завершились setup error из-за намеренно отсутствующей `registration_status_process`; два direct-HTTP negative-сценария не завершились до установленного command timeout 120 секунд. Это подтверждает RED до добавления fixture, без import/syntax ошибки. После review добавлен шестнадцатый сценарий 409; его live-RED не запускался по сохранённому DB blocker.

2. GREEN: добавлены минимальные SQL helpers, fixture и контрактные DB-assertions. Полный live-GREEN не подтверждён.

3. Retest-blocker: `pytest --setup-only` для одного happy-path дошёл до fixture и упал до HTTP с:

   ```text
   psycopg2.OperationalError: connection to server at "127.0.0.1", port 5432 failed: fe_sendauth: no password supplied
   ```

   Assertions, в том числе требование непустого `messageId`, не ослаблялись. После предоставления действующей DB-конфигурации нужно повторить targeted pytest и проверить `messageId=null` через Graylog как evidence среды или продукта.

## Выполненные quality gates

| Команда | Результат |
| --- | --- |
| `pytest tests/tooling/test_force_registration_status_request.py --collect-only -q` | PASS: 16 сценариев собраны после review-исправлений |
| `ruff check tests/tooling/test_force_registration_status_request.py --no-cache` | PASS |
| `ruff format tests/tooling/test_force_registration_status_request.py --check` | PASS |
| `pytest ... --setup-only -q` | BLOCKED: DB password отсутствует |
| Targeted pytest / retest | BLOCKED: та же DB-конфигурация; ранее прямые HTTP-вызовы также превысили 120-секундный лимит |
| `pytest tests/tooling/test_tooling_controller.py tests/tooling/test_force_registration_status_request.py --collect-only -q` | PASS: 40 сценариев собраны после review-исправлений |
| `git diff --check` | PASS |
| `mypy tests/tooling/test_force_registration_status_request.py` | Не завершился за command timeout 120 секунд; результат не интерпретируется как PASS |

## Риски и follow-up

- Требуется настроить пароль для `core_db_session` в окружении запуска; тест не должен подменять или обходить эту конфигурацию.
- Нужно проверить доступность tooling-host отдельно после восстановления DB-доступа: RED direct-HTTP вызовы не вернули ответ в лимит 120 секунд.
- При `messageId=null` необходимо собрать Graylog evidence и классифицировать это как environment/product evidence, а не ослаблять проверку.

## Текст для журнала рабочего времени

Проведён contract-first QA loop для forced registration status request: изучены Jira/Confluence/GitLab и исходники `ausn-core`, добавлены изолированные pytest/DB-сценарии для success, 400, 404 и 409, выполнен RED и статические проверки. Интеграционный retest заблокирован стендовой конфигурацией: PostgreSQL отклонил подключение без пароля (`fe_sendauth: no password supplied`); контрактные assertions не ослаблялись.
