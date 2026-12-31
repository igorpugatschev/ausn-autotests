# Отчёт QA loop: PKAUSN-1882

Дата: 2026-07-15

Режим: `$ausn-qa-loop`, `single-task`

Ветка: `codex/pkausn-1882-acquiring-30233`

Диапазон реализации и review: `2fe7bc3..cc372ec`; исходный commit отчёта: `2e9ea67d72df6e44d5659c14cdfc0623c980df41`.

## Результат

- Статус: `DONE`.
- Добавлено Kafka-покрытие нового префикса `30233`; сохранено регрессионное поведение `30302` и `30232`.
- Проверена точная разметка: расходная комиссия `taxBaseCode=3` на `851.73`, восстановленная база `taxBaseCode=5` на `33245.00`, элемент с `taxBaseCode=1` отсутствует.
- Защитные сценарии для соседнего префикса `30234` и назначения без обязательного маркера не применяют целевое правило.
- Независимый review после follow-up: `PASS`, замечаний Critical/Important нет.
- Продуктовый код, Postman, общие Kafka-клиенты и `C:\work\ausn` не изменялись. Merge, push и записи в Jira/GitLab не выполнялись.

## Источник контракта

- Основной источник: Jira `PKAUSN-1882`. Для ветви с точным регистронезависимым маркером `расчеты по опер. безнал оплаты с исп. бк` к счетам `30302` и `30232` добавляется `30233`; комиссия банка остаётся отдельным расходным `specificItem`.
- Реализация продукта: GitLab MR `!250`, content commit `2c64cd8300cf96cc527a8c3d13fad0ad1670df98`, merge commit `42dd6d7`.
- Правило: `C:\work\ausn\ausn-categorizer\src\main\resources\liquibase\rules\rule-4.4.1-acquiring_incoming_fns.xml`, `ACQUIRING_INCOMING_4_4_1_FNS`, priority `1`, три вычисления markup с кодами `5`, `3`, `5`.
- Стендовая БД: запись `categorizer.rules` для `ACQUIRING_INCOMING_4_4_1_FNS` найдена с `enabled=true`; condition содержит префиксы `30302`, `30232`, `30233` и точный маркер Jira.
- Расхождений между Jira, MR, Liquibase и включённым правилом БД по проверяемой ветви не обнаружено.

## Изменения

- `pytest.ini`: зарегистрирован marker `pkausn_1882`.
- `tests/kafka/categorizer/test_acquiring_incoming_4_4_1_fns.py`: добавлены три account-сценария, два branch guard и точные assertions по markup.
- `tests/data/categorizer/ACQUIRING_INCOMING_4_4_1_FNS/P6_PKAUSN_1882_30233.json`: добавлено минимальное синтетическое Kafka-сообщение.
- `docs/reports/pkausn-1882-qa-loop-report.md`: добавлен настоящий ledger и evidence цикла.

## Тестовые данные

- Тип: синтетический Kafka event без банковских payload и персональных данных из Jira.
- Сумма операции: `32393.27`; комиссия: `851.73`; восстановленная база: `32393.27 + 851.73 = 33245.00`.
- Базовый счёт payer: `30233...`; в параметризации он заменяется на `30302...`, `30232...` и соседний `30234...`.
- Изоляция: `KafkaCategorizerClient._assign_unique_ids` назначает новые идентификаторы корреляции при каждом запуске; ожидание ответа ограничено timeout `30.0` секунд.
- Cleanup consumer-flow не предусмотрен. Остаточный риск коллизий снижен уникальными correlation IDs; средовой риск отражён в ledger.

## Loop ledger

| id | scope | feature | source | source_confidence | user_story | expected_behavior | scenario_type | test_data | current_coverage | status | defect_class | fix | verification | risk | owner_next_step |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QL-1882-01 | PKAUSN-1882 / ACQUIRING_INCOMING_4_4_1_FNS | Эквайринговое зачисление со счёта 30233 | Jira PKAUSN-1882; MR !250; Liquibase 4.4.1; enabled `categorizer.rules` | primary | Как плательщик со счётом 30233, операция с точным маркером должна категоризироваться как эквайринг | Применяется целевое правило; markup равен `3=851.73` и `5=33245.00`; код 1 отсутствует | positive | Synthetic fixture P6; account `30233...`; amount `32393.27`; commission `851.73` | covered | RETESTED_PASS | none | Добавлен новый account-case и точные assertions | marker `5 passed`; module `14 passed, 1 skipped` | Зависимость от доступности Kafka-стенда | qa |
| QL-1882-02 | PKAUSN-1882 / ACQUIRING_INCOMING_4_4_1_FNS | Совместимость счёта 30302 | Jira PKAUSN-1882; MR !250; Liquibase 4.4.1; enabled `categorizer.rules` | primary | Существующий вариант 30302 не должен потеряться после добавления 30233 | Точное назначение применяет правило; markup равен `3=851.73` и `5=33245.00`; код 1 отсутствует | regression | Тот же P6 с заменой payer.account на `30302...` | covered | RETESTED_PASS | none | Добавлен явный regression-case | marker `5 passed`; module `14 passed, 1 skipped` | Зависимость от доступности Kafka-стенда | qa |
| QL-1882-03 | PKAUSN-1882 / ACQUIRING_INCOMING_4_4_1_FNS | Совместимость счёта 30232 | Jira PKAUSN-1882; MR !250; Liquibase 4.4.1; enabled `categorizer.rules` | primary | Существующий вариант 30232 не должен потеряться после добавления 30233 | Точное назначение применяет правило; markup равен `3=851.73` и `5=33245.00`; код 1 отсутствует | regression | Тот же P6 с заменой payer.account на `30232...` | covered | RETESTED_PASS | none | Добавлен явный regression-case | marker `5 passed`; module `14 passed, 1 skipped` | Зависимость от доступности Kafka-стенда | qa |
| QL-1882-04 | PKAUSN-1882 / ACQUIRING_INCOMING_4_4_1_FNS | Защита границы префикса | Jira PKAUSN-1882; MR !250; Liquibase 4.4.1 | primary | Соседний счёт 30234 не должен ошибочно попасть в новую ветвь | При точном маркере правило `ACQUIRING_INCOMING_4_4_1_FNS` не применяется | boundary | Тот же P6 с payer.account `30234...` | covered | RETESTED_PASS | none | Добавлен branch guard без фиксации случайного fallback-правила | marker `5 passed`; module `14 passed, 1 skipped` | Возможен иной корректный fallback; тест утверждает только неприменение target | qa |
| QL-1882-05 | PKAUSN-1882 / ACQUIRING_INCOMING_4_4_1_FNS | Защита обязательного маркера | Jira PKAUSN-1882; MR !250; Liquibase 4.4.1 | primary | Счёт 30233 без точной фразы Jira не должен пройти через проверяемую ветвь | При назначении без `расчеты по опер. безнал оплаты с исп. бк` целевое правило не применяется | negative | Тот же P6; account `30233...`; purpose заменён строкой без обязательного маркера | covered | RETESTED_PASS | none | Добавлен branch guard без фиксации случайного fallback-правила | marker `5 passed`; module `14 passed, 1 skipped` | Возможен иной корректный fallback; тест утверждает только неприменение target | qa |
| QL-1882-06 | PKAUSN-1882 / Kafka response correlation | Асинхронная корреляция результата | QA client `src/clients/kafka.py`; подтверждено успешными marker и module runs | secondary | Каждый сценарий должен дождаться ответа именно на своё сообщение | На каждом запуске назначаются уникальные IDs; ожидание bounded; полученный результат проходит assertions сценария | async | Synthetic P6; уникальные IDs назначаются клиентом; timeout `30.0` | covered | RETESTED_PASS | none | Общий клиент не менялся; существующий механизм переиспользован | marker `5 passed`; module `14 passed, 1 skipped` | Нет явного cleanup; доступность Kafka и consumer влияет на прогон | qa |

## TDD и проверки

### Baseline

- Полный acquiring-модуль до изменений: `9 passed, 1 skipped`.
- Отдельный общий baseline двух затронутых модулей: `12 passed, 1 skipped`. Это другой прогон и он не используется как baseline одного acquiring-модуля.

### RED

Команда:

```powershell
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m dotenv -f C:\Users\qa\PycharmProjects\ausn-qa-project\.env run -- C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest -m pkausn_1882 -v
```

Результат до добавления fixture: `5 failed, 1823 deselected`; все пять падений имели ожидаемую причину `FileNotFoundError: P6_PKAUSN_1882_30233.json`. Ошибок импорта и collection не было. Это запланированный TDD RED, а не дефект продукта.

### GREEN и retest

- Marker после добавления fixture: `5 passed, 1823 deselected`.
- Полный модуль `tests/kafka/categorizer/test_acquiring_incoming_4_4_1_fns.py -v`: `14 passed, 1 skipped in 38.39s`; единственный skip — существующий legacy N2.
- `ruff check tests/kafka/categorizer/test_acquiring_incoming_4_4_1_fns.py`: `All checks passed!`.
- `ruff format tests/kafka/categorizer/test_acquiring_incoming_4_4_1_fns.py --check`: `1 file already formatted`.
- `mypy tests/kafka/categorizer/test_acquiring_incoming_4_4_1_fns.py`: `Success: no issues found in 1 source file`.
- `pytest --collect-only -m pkausn_1882 -q`: `5/1828 tests collected`, `1823 deselected`.
- `git diff --check` и `git diff --cached --check`: exit code `0`, вывода нет.
- Поиск по task scope не выявил токенов, паролей, client secrets или внешних URL.

Первый sandbox-запуск не имел доступа к Redpanda (`WinError 10013`), а Ruff не мог создать внешний `.ruff_cache`. Те же команды были повторены с разрешённым доступом и завершились успешно; это устранённое ограничение окружения, не функциональный дефект и не flaky результата.

## Независимый review

- Диапазон реализации проверен независимо.
- Первичный verdict: `PASS`, Critical/Important замечаний нет; единственный Minor относился к устаревшему заголовочному docstring модуля.
- Follow-up commit `cc372ecf8c47681849fd1788d5c8396d30d0b2ea` изменил только docstring и разделил 10 baseline-сценариев и 5 сценариев PKAUSN-1882; исполняемый код не менялся.
- Итоговый verdict после follow-up: `PASS`.

## Риски и ручные решения

- Асинхронный прогон зависит от Kafka/Redpanda и consumer категоризатора; timeout ограничивает ожидание, но не устраняет средовую зависимость.
- Общий Kafka client не менялся: task-specific точные assertions оставлены в функциональном тесте, чтобы не расширять ownership и не влиять на другие правила.
- Negative/boundary cases проверяют только неприменение целевого правила. Конкретный fallback не закреплён, поскольку для него нет первичного контракта в scope PKAUSN-1882.
- Postman не изменялся: pytest является первичным QA-покрытием для точной бизнес-разметки этой задачи.

## Текст для журнала времени

Проведён contract-first QA loop по PKAUSN-1882: сопоставлены Jira, GitLab MR !250 (content `2c64cd8`, merge `42dd6d7`), Liquibase-правило 4.4.1 и включённая запись `categorizer.rules`. Добавлены Kafka-сценарии для нового префикса 30233 и регрессии 30302/30232, а также защитные проверки соседнего 30234 и отсутствия точного маркера `расчеты по опер. безнал оплаты с исп. бк`. Проверена точная разметка комиссии: `taxBaseCode=3` на `851.73`, восстановленная база `taxBaseCode=5` на `33245.00`, код 1 отсутствует. Выполнен TDD RED (`5 FileNotFoundError` до fixture), GREEN marker (`5 passed`) и полный retest acquiring-модуля (`14 passed, 1 skipped`), а также Ruff, format-check, mypy, collect-only, diff-check, проверка scope и отсутствия секретов. Независимый review после follow-up завершён с verdict `PASS`, Critical/Important замечаний нет.
