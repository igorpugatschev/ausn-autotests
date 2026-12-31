# QA-TASK-FLOW: PKAUSN-1594 — отчет

**Дата:** 2026-06-23
**Задача:** PKAUSN-1594 — Админ Панель. Backend: Карточка операции. Процессы. POST Перезапуск отмены
**Статус Jira:** In Test
**Итог QA:** PASSED. Автотесты добавлены, админские сценарии переведены на актуальное получение валидного токена, статические проверки, collection и live-прогон по `pkausn_1594` проходят.

## Источники

- Jira: `PKAUSN-1594`, `Админ Панель. Backend: Карточка операции. Процессы. POST Перезапуск отмены`.
- Jira description: разработка `POST /api/v1/admin/operations/{operationId}/processes/cancel-restart`, ссылка на Confluence page `191365480`.
- Jira links/comments: commits и merge requests по `ausn-core` и `ausn-admin-backend`, ветка `feature/PKAUSN-1594`, merge в `develop` зафиксирован 2026-06-22.
- Confluence: `[Карточка Оп - Процессы] 6.3 API-контракт`, pageId `191365480`, version `15`, раздел `4. Перезапуск отмены операции`; комментариев, labels и attachments нет.
- OpenAPI admin-backend: `C:\work\ausn\ausn-api\admin-backend\openapi.yaml`, `POST /operations/{operationId}/processes/cancel-restart`.
- OpenAPI core-integration: `C:\work\ausn\ausn-api\core-integration\openapi.yaml`, `POST /operations/{operationId}/processes/cancel-restart`.
- Исходники core: `OperationProcessRules`, `OperationCancelProcessService`, `OperationCancelProcessControllerTest`.
- Исходники admin-backend: `OperationCancelRestartControllerTest`.

## Jira

- Created: `2026-04-30T10:25:06.487+0000`.
- Updated: `2026-06-23T07:26:14.647+0000`.
- Issue type: `Task`.
- Priority: `Medium`.
- Assignee: `Коноплев Дмитрий Юрьевич`.
- Reporter: `Терских Даниил Юрьевич`.
- Labels: `Backend`.
- Watchers: 2.
- Status history: `Backlog` -> `Разработка` -> `In Test`.
- Available transitions: `Done`, `Готово для теста`, `Готово для ревью (2)`, `Взять в работу (2)`, `Выбрать для работы`, `Вернуть в бэклог`, `Document`.
- Worklog total по Jira: `15h`.

## Контракт

- `POST /api/v1/admin/operations/{operationId}/processes/cancel-restart`
- Успех: `200 OK`, запись `operations_cancel` переводится в `CREATED`.
- Разрешенные исходные статусы отмены: `FAILED`, `FINAL_NOT_FOUND`.
- Запрет действия: `409 ACTION_NOT_ALLOWED`, если запись отмены отсутствует или статус не допускает перезапуск. Сообщение из Confluence/OpenAPI/source начинается с `Перезапуск отмены невозможен. Проверьте текущий статус`.
- Неизвестная операция: `404`.
- Без авторизации или с невалидным токеном: `401`.

## Автотесты

Файл: `tests/api/test_admin_operation_processes.py`

| ID | Проверка | Ожидание |
| --- | --- | --- |
| TC-1594-01 | `FAILED -> CREATED` через cancel-restart | `200`, статус отмены в БД стал `CREATED`, история создана |
| TC-1594-02 | `FINAL_NOT_FOUND -> CREATED` через cancel-restart | `200`, статус отмены в БД стал `CREATED` |
| TC-1594-03 | Перезапуск без записи `operations_cancel` | `409`, запись отмены не создана |
| TC-1594-04 | Перезапуск при `operations_cancel.CREATED` | `409`, статус не изменился |
| TC-1594-05 | Неизвестная операция | `404` |
| TC-1594-06 | Запрос без авторизации | `401` |
| TC-1594-07 | Невалидный токен | `401` |

## Запуск

```bash
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m ruff check tests\api\test_admin_operation_processes.py --no-cache
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m ruff format --no-cache tests\api\test_admin_operation_processes.py --check
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m ruff check src\config\settings.py tests\conftest.py tests\unit\test_admin_auth_fixtures.py tests\api\test_admin_panel.py tests\api\test_admin_operation_processes.py scripts\generate_manual_postman_collections.py scripts\run_manual_postman_collections.py --no-cache
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m ruff format --no-cache src\config\settings.py tests\conftest.py tests\unit\test_admin_auth_fixtures.py tests\api\test_admin_panel.py tests\api\test_admin_operation_processes.py scripts\generate_manual_postman_collections.py scripts\run_manual_postman_collections.py --check
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest tests\unit\test_admin_auth_fixtures.py -q --tb=short
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest tests\api\test_admin_panel.py::TestAuthLogin tests\api\test_admin_panel.py::TestAuthLogout -q -s --tb=short
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest tests\api\test_admin_panel.py tests\api\test_admin_bank_rights.py tests\api\test_admin_operation_processes.py --collect-only -q
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest -m pkausn_1594 --collect-only -q
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest -m pkausn_1594 -q -s --tb=short
```

Результат:

- `ruff check`: `All checks passed!`
- `ruff format --check`: `7 files already formatted`
- unit-проверка admin auth fixtures: `3 passed`
- live auth-only: `3 passed in 6.14s`
- collection по админским сценариям: `68 tests collected`
- `collect-only pkausn_1594`: `7 tests collected`
- live pytest с admin auth из локального `.env` через `/api/v1/admin/auth/login` и DB-настройками из основной `.env`: `7 passed, 1533 deselected in 108.64s`
- Postman/manual checklist JSON после точечной синхронизации: `json ok`

## Ревью админских сценариев

- `tests/api/test_admin_panel.py`, `tests/api/test_admin_bank_rights.py` и `tests/api/test_admin_operation_processes.py`: защищенные сценарии используют `admin_auth_headers`; негативные проверки без авторизации и с невалидным токеном оставлены без валидного токена намеренно.
- `tests/conftest.py`: получение admin Bearer-токена теперь поддерживает прямой `ADMIN_AUTH_TOKEN`, актуальный JSON login через `/api/v1/admin/auth/login` с `accessToken` и legacy password grant с `access_token`.
- `scripts/generate_manual_postman_collections.py`, `scripts/run_manual_postman_collections.py`, Postman environment и сгенерированные manual-regression collections переведены на тот же login-flow; старый password grant оставлен fallback-ом.
- Для `cancel-restart` позитивные проверки стабилизированы под живой стенд: обязательным остается history-переход в `CREATED`, а текущий `operations_cancel.status` допускает `CREATED` или `SENT`, потому что штатная `sendOperationCancel` job может сразу подхватить созданную запись.
- Консольный вывод Loguru для Windows/CP1251 защищен от `UnicodeEncodeError`; повторный live auth-only прогон прошел без stacktrace логгера.

## Ограничения

- В `C:\tmp\ausn-qa-project-pkausn-1594\.env` сохранены только admin-auth параметры; файл игнорируется git и не коммитится.
- Для worktree `C:\tmp\ausn-qa-project-pkausn-1594` DB-пароль не хранится локально; при live-прогоне он был взят из основной `.env` только в переменную процесса и не выводился.
- OAuth `code` и токены из исходного примера устарели 2026-06-22; актуальный токен был получен через `/auth/login`.
- Полная повторная генерация Postman после стабилизации async-проверки `cancel-restart` не запускалась из-за лимита approval; устаревшие блоки `api_admin_operation_processes.manual_checklist.json` обновлены точечно и JSON валиден.
- Feature-ветка закоммичена и запушена; merge в `develop/main`, обновление зеркала и индексация SocratiCode выполняются отдельным delivery-flow шагом.
