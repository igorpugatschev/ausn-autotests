# PKAUSN-1672 — QA loop report

Дата: 2026-07-16  
Режим: `single-task` после снятия ограничения read-only  
Итоговый статус: `DONE_WITH_CONCERNS`

## Источники контракта

- Jira PKAUSN-1672.
- Confluence, страница 191365917, версия 13: история привязки и отвязки банка.
- `C:\work\ausn\ausn-api\admin-backend\openapi.yaml` и OpenAPI `ausn-core`.
- Реализация `ausn-core`, commit `9fb9acc4`, и `ausn-admin-backend`, commit `dd12003`.
- Продуктовые controller/service tests и поиск SocratiCode по релевантным проектам.

Контрактный конфликт локализован в таблице Confluence: она называет обязательный path-параметр `operationId`, но URI на той же странице, Jira, оба OpenAPI, routing и реализация используют `{inn}`. Автотесты следуют фактическому endpoint-контракту `{inn}`; расхождение документации остаётся на human review.

## Реализованные сценарии

В новом файле `tests/api/test_admin_bind_processes.py` реализовано девять сценариев:

1. Пустая страница для существующего профиля без процессов.
2. `404` для неизвестного профиля.
3. `400` для недопустимого статуса.
4. `400` для недопустимого размера страницы.
5. `401` без авторизации.
6. Фильтрация процесса привязки по `processId`.
7. Объединение BIND, MANUAL_UNBIND и AUTO_UNBIND, mapping статусов и сортировка по убыванию.
8. Фильтрация успешных процессов.
9. Ограничение `pageSize` и проверка metadata пагинации.

Тесты создают уникальный ИНН и собственные profile/message/manual/auto записи с точечной очисткой.

## Loop ledger

| id | scope | feature | source | source_confidence | user_story | expected_behavior | scenario_type | test_data | current_coverage | status | defect_class | fix | verification | risk | owner_next_step |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QL-1672-01 | PKAUSN-1672 / empty bind history | Пустая история привязки | Jira, OpenAPI и controller tests | primary | Администратор открывает существующего налогоплательщика без процессов | API возвращает успешную пустую страницу | positive, boundary | Профиль без bind/unbind records | covered | BLOCKED | environment_issue | Добавлен pytest empty page | Собран; live-run пропущен без admin-auth | Не согласован точный текст сообщения | qa |
| QL-1672-02 | PKAUSN-1672 / unknown profile | Проверка отсутствующего профиля | Реализация core/admin и controller tests | primary | Администратор запрашивает неизвестный ИНН | API возвращает `404` | negative, regression | Гарантированно отсутствующий уникальный ИНН | covered | BLOCKED | environment_issue | Добавлен pytest `404` | Собран; live-run пропущен без admin-auth | Нет | qa |
| QL-1672-03 | PKAUSN-1672 / invalid status | Валидация фильтра статуса | OpenAPI и admin controller | primary | Клиент передаёт неподдерживаемый статус | API возвращает `400` | negative, boundary | Недопустимый status | covered | BLOCKED | environment_issue | Добавлен validation pytest | Собран; live-run пропущен без admin-auth | Не покрыта вся матрица query validation | qa |
| QL-1672-04 | PKAUSN-1672 / invalid pageSize | Валидация пагинации | OpenAPI и admin controller | primary | Клиент передаёт недопустимый размер страницы | API возвращает `400` | negative, boundary | Значение pageSize вне допустимого диапазона | covered | BLOCKED | environment_issue | Добавлен pagination validation pytest | Собран; live-run пропущен без admin-auth | Не проверена верхняя граница допустимого диапазона | qa |
| QL-1672-05 | PKAUSN-1672 / authorization | Контроль доступа | Admin API security contract | primary | Неавторизованный клиент запрашивает историю | API возвращает `401` | permissions, regression | Запрос без auth-заголовка | covered | TESTED_PASSING | none | Добавлен permissions pytest | Live-run: 1 тест успешно | Нет | agent |
| QL-1672-06 | PKAUSN-1672 / processId filter | Поиск операции привязки | Jira, OpenAPI и core implementation | primary | Администратор ищет bind process по ID | Возвращается только соответствующая операция | positive, regression | Bind message request с известным ID | covered | BLOCKED | environment_issue | Добавлен pytest processId filter | Собран; live-run пропущен без admin-auth | Не покрыты ID manual/auto unbind | qa |
| QL-1672-07 | PKAUSN-1672 / aggregate history | Единая история bind/unbind | Jira, Confluence, OpenAPI и core implementation | primary | Администратор видит все способы привязки и отвязки | BIND, MANUAL_UNBIND и AUTO_UNBIND объединены, статусы отображены и записи отсортированы по убыванию | positive, regression | Собственные bind, manual-unbind и auto-unbind записи | covered | BLOCKED | environment_issue | Добавлены mapping/order assertions | Собран; live-run пропущен без admin-auth | Action flags ещё не покрыты | qa |
| QL-1672-08 | PKAUSN-1672 / success status | Фильтрация успешных операций | Jira, Confluence и core implementation | primary | Администратор отбирает успешные операции | В результате остаются только операции с отображаемым статусом успеха | positive, boundary | Операции с различными исходными статусами | covered | BLOCKED | environment_issue | Добавлен pytest success filter | Собран; live-run пропущен без admin-auth | Не покрыта полная status mapping matrix | qa |
| QL-1672-09 | PKAUSN-1672 / pagination | Пагинация истории | OpenAPI и core/admin implementation | primary | Администратор ограничивает размер страницы | Количество записей ограничено, metadata отражает страницу и общее количество | positive, boundary | Не менее трёх операций, pageSize меньше набора | covered | BLOCKED | environment_issue | Добавлен pytest pagination metadata | Собран; live-run пропущен без admin-auth | Не покрыты последняя и пустая страницы | qa |
| QL-1672-10 | PKAUSN-1672 / endpoint path | Идентификатор налогоплательщика в пути | Confluence 191365917 v13 против URI, Jira, OpenAPI и реализации | conflict | Администратор запрашивает историю конкретного налогоплательщика | Фактический route использует `{inn}`; таблица документации ошибочно требует `operationId` | regression | Уникальный ИНН | partial | DONE_WITH_CONCERNS | contract_conflict | Тесты используют подтверждённый route `{inn}`; документация не изменялась | Collection успешна; human-review документации не выполнен | Ручные клиенты могут сформировать неверный запрос по таблице Confluence | human |

## Проверки

- Collection: `pytest -m pkausn_1672 --collect-only -q` — собрано 9 тестов.
- Live: `pytest -m pkausn_1672` — 1 тест успешно, 8 пропущены из-за отсутствия admin-auth.
- `ruff check`, `ruff format --check` и `mypy` — успешно.

## Остаточные риски и следующий шаг

- Исправить в таблице Confluence `operationId` на `inn` либо официально переопределить контракт.
- Добавить проверки action flags после согласования их полной матрицы.
- Уточнить включительность границ date-фильтров и автоматизировать date boundary.
- После выдачи admin-auth выполнить live-retest восьми пропущенных сценариев.

## Журнал времени

PKAUSN-1672 — 0,3 ч: анализ трёх источников истории, подготовка тестовых данных, реализация девяти API-сценариев, статические проверки и стендовый запуск.
