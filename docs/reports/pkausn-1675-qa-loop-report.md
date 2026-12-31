# QA loop: ручная отвязка партнёра через Admin Panel

Статус: **DONE_WITH_CONCERNS**.

Jira используется только для traceability. Ожидаемое поведение подтверждено первичными
источниками:

- Confluence, страница `191365917`, версия 14;
- OpenAPI `C:\work\ausn\ausn-api\admin-backend\openapi.yaml`: запрос с `inn`,
  `200` с JSON-строкой `"OK"`, `409 ACTION_NOT_ALLOWED`;
- исходники `ausn-core`: `ForceUnbindPartnerAdminService`, `BindProcessRules`,
  `UnbindPartnerRequestService` и тест `ForceUnbindPartnerAdminControllerTest`;
- исходники `ausn-admin-backend`: `ForceUnbindPartnerControllerTest`, включая
  `401`, `400` и проксирование `409`;
- GitLab MR `ausn-core!614`, `ausn-admin-backend!45` и `ausn-admin-backend!46`;
- Jira `PKAUSN-1675` — происхождение требования, не источник тестовой таксономии.

## Объём и тестовые данные

Добавлен изолированный API-модуль для
`POST /api/v1/admin/tooling/force-unbind-partner-request`. Каждый позитивный или
конфликтный сценарий создаёт собственный уникальный 12-значный ИНН и профиль
`AUSN_CLIENT/BIND`. Конфликтный сценарий дополнительно создаёт ровно один процесс
`PROCESSING`. Позитивная проверка после появления процесса выдерживает bounded
stability window и повторно подтверждает, что появился ровно один новый process
ID со статусом `PROCESSING` и ровно один новый `message_requests` типа
`UNBIND_PARTNER_WITH_INN_POST`.

Cleanup ограничен точным тестовым ИНН и выполняется в FK-безопасном порядке:
`unbind_partner_process`, связанные `message_requests`, `auto_unbind_processes`,
`taxpayers_on_dbo`, затем `profiles`. Cleanup повторяется в bounded retry-loop и
завершается только после устойчивого отсутствия собственных process/message rows.
Общие fixtures и конфигурация не изменялись.
Номер Jira отсутствует в имени теста, pytest-маркерах и Allure taxonomy.

## Loop ledger

| ID | Функциональное поведение | Источник контракта | Покрытие | Результат |
|---|---|---|---|---|
| ADMIN-MANUAL-UNBIND-01 | Валидный запрос возвращает `200` и `"OK"`, устойчиво создаются один `PROCESSING` process и один unbind message request | OpenAPI; `ForceUnbindPartnerAdminControllerTest`; `ForceUnbindPartnerControllerTest` | Профиль `AUSN_CLIENT/BIND`, bounded polling и stability window обоих наборов ID | TESTED_FAILING: стенд вернул `200` с пустым телом вместо JSON-строки `"OK"` |
| ADMIN-MANUAL-UNBIND-02 | Невалидный `inn` возвращает `400`, процесс не создаётся | OpenAPI pattern/required; `ForceUnbindPartnerControllerTest` | missing, null, empty, non-numeric, 13 digits | RETESTED_PASS |
| ADMIN-MANUAL-UNBIND-03 | Запрос без авторизации возвращает `401` | `ForceUnbindPartnerControllerTest` | Запрос без `Authorization` | RETESTED_PASS |
| ADMIN-MANUAL-UNBIND-04 | Любая запрещающая ветвь rules возвращает `409 ACTION_NOT_ALLOWED` с точным message и ISO-8601 timestamp без новых process/message rows | OpenAPI; `BindProcessRules`; `ForceUnbindPartnerAdminService` | Missing profile; manual INIT/PROCESSING; registration status; NOT_BIND; DBO; auto NEW/PROCESSING; bind request IN_PROGRESS | RETESTED_PASS |
| ADMIN-MANUAL-UNBIND-05 | Недостаточные права возвращают `403 PERMISSIONS_DENIED` | OpenAPI | Не реализовано: нет подтверждённой fixture с ограниченной admin-ролью | NOT_COVERED |
| ADMIN-MANUAL-UNBIND-06 | Внутренняя ошибка core проксируется как `500` | OpenAPI; `ForceUnbindPartnerControllerTest` | Не реализовано: управляемая инъекция ошибки core недоступна в стендовом pytest | NOT_COVERED |

## Матрица бизнес-ветвей `BindProcessRules.isUnbindPossible`

| Ветвь | Текущее evidence в продуктовых тестах | Live QA-покрытие |
|---|---|---|
| Профиль по ИНН отсутствует | `ForceUnbindPartnerAdminControllerTest.should return 409 ACTION_NOT_ALLOWED when taxpayer not found` | Реализован в 409-матрице; live run не подтверждён |
| `registrationStatus != AUSN_CLIENT` | Явный отдельный кейс в найденном `ForceUnbindPartnerAdminControllerTest` отсутствует | Реализован в 409-матрице; live run не подтверждён |
| `bindPartnerStatus == NOT_BIND` | Входит в правила `BindProcessRules`; отдельный controller-case не найден | Реализован в 409-матрице; live run не подтверждён |
| ИНН присутствует в `taxpayers_on_dbo` | `ForceUnbindPartnerAdminControllerTest.should return 409 ACTION_NOT_ALLOWED when taxpayer is in DBO` | Реализован в 409-матрице; live run не подтверждён |
| Активный manual unbind (`INIT/PROCESSING`) | Правило зафиксировано в `BindProcessRules`; смежные restart/auto-unbind product tests подтверждают guard | `INIT` реализован в матрице, `PROCESSING` — отдельным case; live run не подтверждён |
| Активный auto unbind (`NEW/PROCESSING`) | `ToolingControllerTest` и `AutoUnbindServiceTest` подтверждают блокировку/пропуск в core flow | Оба статуса реализованы в 409-матрице; live run не подтверждён |
| Bind request в `IN_PROGRESS` | Правило зафиксировано в `BindProcessRules`; отдельный admin controller-case не найден | Реализован в 409-матрице; live run не подтверждён |
| Все запреты отсутствуют | `ForceUnbindPartnerAdminControllerTest.should return 200 OK when unbind is possible` | `ADMIN-MANUAL-UNBIND-01`, но live run не подтверждён |

OpenAPI не перечисляет `400` и `401` в секции endpoint, но эти ответы подтверждены
схемой входных данных, security-слоем и `ForceUnbindPartnerControllerTest`.
Для `403` OpenAPI задаёт контракт, но подходящая роль/fixture не подтверждена.
Для `500` OpenAPI и source test подтверждают контракт, но стендовый способ
управляемо вызвать ошибку отсутствует. Поэтому эти строки оставлены
`NOT_COVERED`, а не выданы за проверенные.

## Верификация

- Первичный collect: `7 tests collected`, без import/marker errors.
- Первичный targeted pytest: остановлен по bounded timeout 180 секунд. На момент
  остановки: success — `ERROR`; четыре validation case — `ERROR`; no-auth —
  `FAILED`; conflict — `ERROR`. Полный traceback не был напечатан до принудительной
  остановки.
- Изолированный no-auth retest: дважды остановлен по timeout (60 и 45 секунд).
  Последний доступный лог заканчивается на отправке `POST`; лог о полученном
  HTTP-ответе отсутствует. Полного traceback нет, поэтому причина остаётся
  **unknown**; инфраструктурная или сетевая проблема вероятна, но не доказана.
  Это не классифицируется как подтверждённый продуктовый дефект.
- Свежий изолированный live retest
  `pytest tests\api\test_admin_force_unbind_partner.py::TestAdminManualPartnerUnbind::test_request_without_authorization_returns_401 -q`
  успешно получил HTTP `401`: `1 passed in 0.85s`. Маршрут admin-backend доступен;
  `ADMIN-MANUAL-UNBIND-03` переведён в `RETESTED_PASS`.
- Авторизованные live-сценарии используют общую fixture `admin_auth_headers` и
  утилиту `get_admin_bearer_token`. Параметры `ADMIN_AUTH_URL`,
  `ADMIN_AUTH_USERNAME` и `ADMIN_AUTH_PASSWORD` загружены из `.env`; реальный
  `/auth/login` вернул HTTP `200`.
- Полный post-fix live retest: `15 passed, 1 failed in 214.88s`. Успешно
  подтверждены validation `400`, no-auth `401` и вся матрица business-rule
  conflicts `409`.
- Единственное падение — позитивный сценарий: endpoint выполнил запрос и вернул
  HTTP `200`, но тело ответа оказалось пустым (`JSONDecodeError`) вместо
  предусмотренной OpenAPI и продуктовыми controller-тестами JSON-строки `"OK"`.
- Первая post-fix collection: `8 tests collected` (добавлен обязательный null
  case), без import/marker errors. После расширения business-rule matrix выполнена
  новая collection; её результат указан ниже в актуальном verification evidence.
- Актуальная collection после расширения business-rule matrix:
  `16 tests collected in 0.09s`, без import/marker errors.
- `ruff check --no-cache tests\api\test_admin_force_unbind_partner.py`:
  `All checks passed!`.
- `ruff format --check --no-cache tests\api\test_admin_force_unbind_partner.py`:
  `1 file already formatted`.
- `mypy --no-incremental tests\api\test_admin_force_unbind_partner.py`:
  `exit 0`; выведено информационное примечание о неиспользованных sections и
  `Success: no issues found in 1 source file`.

## Self-review и остаточные риски

- Имена описывают функциональность, а не Jira.
- Traceability и стратегия собственных тестовых данных зафиксированы.
- Cleanup не затрагивает чужие ИНН.
- Секреты, токены, raw payload dumps и посторонние артефакты не добавлены.
- Общие fixtures/config и Postman не изменялись.
- No-auth и авторизованные live contract-проверки выполнены через штатную
  утилиту авторизации. Остаточный concern относится только к нарушению контракта
  тела позитивного ответа `200`; ослаблять проверку до одного status code нельзя.

## Краткая запись для журнала времени

Исследованы OpenAPI и реализации admin-backend/ausn-core для ручной отвязки
партнёра; добавлены pytest cases для позитивного запуска, матрицы валидации, 401
и всех ветвей 409 без дубля с изолированными DB-данными и cleanup; выполнены
collect и static checks. Live retest через штатную утилиту авторизации:
`15 passed, 1 failed`; validation, `401` и вся матрица `409` подтверждены.
Позитивный сценарий выявил `200` с пустым телом вместо контрактного `"OK"`.
Итог `DONE_WITH_CONCERNS`.
