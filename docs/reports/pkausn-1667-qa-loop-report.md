# PKAUSN-1667 — QA loop report

Дата: 2026-07-16  
Режим: `single-task` после снятия ограничения read-only  
Итоговый статус: `DONE_WITH_CONCERNS`

## Источники контракта

- Jira PKAUSN-1667 и связанный дефект PKAUSN-1886.
- Confluence, страница 191365915, версия 14: история постановки и снятия с учёта.
- `C:\work\ausn\ausn-api\admin-backend\openapi.yaml`.
- Реализация `ausn-core`, commit `05220b6c`, и `ausn-admin-backend`, commit `bd14d25`.
- Продуктовые controller/service tests и поиск SocratiCode по релевантным проектам.

Основной контракт подтверждает `GET /api/v1/admin/taxpayers/{inn}/processes/registration`, объединение событий постановки и снятия, фильтрацию, сортировку и пагинацию. PKAUSN-1886 влияет только на фильтр снятия по UUID `processId`: при воспроизведении известного ответа `400` тест динамически отмечается `xfail`, остальные сценарии не блокируются.

## Реализованные сценарии

В новом файле `tests/api/test_admin_registration_processes.py` реализовано восемь сценариев:

1. Объединение постановки и снятия и сортировка по `updatedAt`.
2. Фильтрация по успешному статусу.
3. Пустая история для существующего профиля.
4. `404` для неизвестного налогоплательщика.
5. `400` для недопустимого статуса.
6. `401` без авторизации.
7. Фильтрация постановки по числовому `processId`.
8. Фильтрация снятия по UUID `processId` с динамическим `xfail` для PKAUSN-1886.

Данные постановки и снятия создаются изолированно и очищаются после сценариев.

## Loop ledger

| id | scope | feature | source | source_confidence | user_story | expected_behavior | scenario_type | test_data | current_coverage | status | defect_class | fix | verification | risk | owner_next_step |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QL-1667-01 | PKAUSN-1667 / `GET .../processes/registration` | Единая история регистрации | Jira, Confluence 191365915 v14, OpenAPI, core/admin implementation | primary | Администратор просматривает постановку и снятие в одной истории | Ответ содержит оба типа событий и сортируется по `updatedAt` по убыванию | positive, regression | Изолированные registration/unregistration records; cleanup fixture | covered | BLOCKED | environment_issue | Добавлен контрактный pytest | Собран; live-run пропущен без admin-auth | Стендовый mapping не подтверждён | qa |
| QL-1667-02 | PKAUSN-1667 / status filter | Фильтрация истории по статусу | Jira, Confluence и OpenAPI | primary | Администратор отбирает успешные процессы | Возвращаются только процессы с успешным отображаемым статусом | positive, boundary | Набор процессов с различными статусами | covered | BLOCKED | environment_issue | Добавлен pytest status filter | Собран; live-run пропущен без admin-auth | Не покрыта полная матрица статусов | qa |
| QL-1667-03 | PKAUSN-1667 / empty history | Пустая история регистрации | OpenAPI и controller tests | primary | Администратор открывает существующего налогоплательщика без процессов | API возвращает успешный пустой результат | positive, boundary | Профиль без registration records | covered | BLOCKED | environment_issue | Добавлен pytest empty result | Собран; live-run пропущен без admin-auth | Формат сообщения пустого результата требует наблюдения | qa |
| QL-1667-04 | PKAUSN-1667 / unknown taxpayer | Проверка отсутствующего профиля | Controller tests и реализация | primary | Администратор запрашивает неизвестный ИНН | API возвращает `404` | negative, regression | Гарантированно отсутствующий уникальный ИНН | covered | BLOCKED | environment_issue | Добавлен pytest `404` | Собран; live-run пропущен без admin-auth | Нет | qa |
| QL-1667-05 | PKAUSN-1667 / invalid status | Валидация status filter | OpenAPI и admin controller | primary | Клиент передаёт неподдерживаемый статус | API возвращает `400` | negative, boundary | Недопустимое строковое значение status | covered | BLOCKED | environment_issue | Добавлен validation pytest | Собран; live-run пропущен без admin-auth | Не покрыты все ошибочные query combinations | qa |
| QL-1667-06 | PKAUSN-1667 / authorization | Контроль доступа | Admin API security contract | primary | Неавторизованный клиент запрашивает историю | API возвращает `401` | permissions, regression | Запрос без auth-заголовка | covered | TESTED_PASSING | none | Добавлен permissions pytest | Live-run: 1 тест успешно | Нет | agent |
| QL-1667-07 | PKAUSN-1667 / numeric processId | Поиск постановки по идентификатору | Jira, Confluence и core implementation | primary | Администратор ищет процесс постановки по числовому ID | Возвращается соответствующий процесс постановки | positive, regression | Registration record с известным числовым ID | covered | BLOCKED | environment_issue | Добавлен pytest numeric filter | Собран; live-run пропущен без admin-auth | Стендовый результат не подтверждён | qa |
| QL-1667-08 | PKAUSN-1667 / UUID processId | Поиск снятия по идентификатору | Jira/Confluence contract; PKAUSN-1886 | primary | Администратор ищет процесс снятия по UUID | UUID-фильтр возвращает соответствующий процесс снятия | positive, regression | Unregistration record с известным UUID | covered | DONE_WITH_CONCERNS | product_bug | Добавлен динамический `xfail` только для известного ответа PKAUSN-1886 | Собран; live-run пропущен без admin-auth | Пока дефект активен, ожидается `400` вместо результата | dev |

## Проверки

- Collection: `pytest -m pkausn_1667 --collect-only -q` — собрано 8 тестов.
- Live: `pytest -m pkausn_1667` — 1 тест успешно, 7 пропущены из-за отсутствия admin-auth.
- `ruff check`, `ruff format --check` и `mypy` — успешно.

## Остаточные риски и следующий шаг

- PKAUSN-1886 аффектит только UUID-фильтрацию снятия: тест сохраняет контрактное ожидание и не маскирует иной вид ошибки.
- После исправления PKAUSN-1886 динамический `xfail` перестанет срабатывать и сценарий должен проходить как обычный тест.
- После выдачи admin-auth требуется live-retest семи пропущенных сценариев и расширение матрицы дат, пагинации и action-флагов.

## Журнал времени

PKAUSN-1667 — 0,3 ч: анализ объединённого контракта, подготовка данных, реализация восьми API-сценариев, статические проверки и стендовый запуск.
