# PKAUSN-1792 — QA Loop Report

**Дата:** 2026-07-14
**Режим:** `single-task`
**Статус:** `DONE`

## Источники контракта

- Jira PKAUSN-1792, критерии приёмки: для счёта получателя `47422*` маркеры `комис` или `тариф` включают `BANK_COMMISSION_OUTGOING_4_7_1` с `taxBaseCode=3`; один счёт без этих маркеров недостаточен.
- `C:\work\ausn\ausn-categorizer\src\main\resources\liquibase\rules\rule-4.7.1-bank_commission_outgoing.xml`.
- `categorizer.rules`: правило включено, priority=7, `computation=amount`, `foreignComputation=foreignCurrencyAmount`.
- GitLab MR !248 / merge commit `0d2f21e`; продуктовый commit `5aab466`.
- SocratiCode: `C:\work\ausn\ausn-categorizer` и QA-проект имеют статус `green`.

## Ledger

| id | scope | feature | source | source_confidence | user_story | expected_behavior | scenario_type | test_data | current_coverage | status | defect_class | fix | verification | risk | owner_next_step |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QL-001 | PKAUSN-1792 / Kafka | Банковская комиссия 47422 | Jira AC1 + DB + Liquibase | primary | Как налогоплательщик, я получаю корректную разметку комиссии банка | `47422* + комис` → `BANK_COMMISSION_OUTGOING_4_7_1`, code 3, amount целиком | positive | `47422_commission.json`, уникальные correlation IDs | automated | RETESTED_PASS | coverage_gap | Добавлен Kafka pytest | `5 passed`; модуль `26 passed` | mitigated | maintain |
| QL-002 | PKAUSN-1792 / Kafka | Тариф 47422 | DB + Liquibase | primary | Маркер тарифа не зависит от регистра | `47422* + ТАРИФ` → правило 4.7.1, code 3 | boundary | `47422_tariff_uppercase.json` | automated | RETESTED_PASS | coverage_gap | Добавлен Kafka pytest | `5 passed`; модуль `26 passed` | mitigated | maintain |
| QL-003 | PKAUSN-1792 / Kafka | 47422 без маркеров | Jira AC2 + DB | primary | Счёт сам по себе не означает комиссию | Правило 4.7.1 не применяется | negative | `47422_no_marker.json` | automated | RETESTED_PASS | coverage_gap | Добавлен Kafka pytest | `SIMPLE_OUTGOING`; модуль `26 passed` | mitigated | maintain |
| QL-004 | PKAUSN-1792 / Kafka | Запрет широкого маркера плат | Jira + DB | primary | Широкий маркер не даёт false positive | `47422* + плат` не применяет правило 4.7.1 | regression | `47422_payment_only.json` | automated | RETESTED_PASS | coverage_gap | Добавлен Kafka pytest | `SIMPLE_OUTGOING`; модуль `26 passed` | mitigated | maintain |
| QL-005 | PKAUSN-1792 / Kafka | Overlap с зарплатой | Liquibase + product test | secondary | Более специфичное зарплатное правило сохраняет приоритет | `47422* + заработная плата` → `EMPLOYEE_PAYMENTS_4_10` | regression | `47422_salary_overlap.json` | automated | RETESTED_PASS | coverage_gap | Добавлен Kafka pytest | `EMPLOYEE_PAYMENTS_4_10`; модуль `26 passed` | mitigated | maintain |

## Проверки

- Baseline: 21 тест собран, `ruff check --no-cache` прошёл.
- TDD RED: до добавления fixtures — `5 failed, 21 deselected` с ожидаемым `FileNotFoundError`.
- После восстановления `RS office VPN` Redpanda Console API и обязательные MCP доступны.
- Первый активный прогон выявил ошибку окружения worktree: `.env` не был загружен, поэтому PostgreSQL возвращал `fe_sendauth: no password supplied`. Код не изменялся; существующий `.env` передан только окружению pytest-процесса.
- Targeted post-fix retest: `5 passed, 21 deselected` за 12,38 с.
- Полный модуль правила 4.7.1: `26 passed` за 44,71 с.
- `ruff check` — pass; `ruff format --check` — pass; `git diff --check` — pass.
- Независимый review diff `b9e4189..57d60c3`: `APPROVE`, findings отсутствуют.
- Реализация: commits `40c829e` и `57d60c3` в ветке `codex/pkausn-1792-bank-commission`.

## Краткий отчёт для журнала

PKAUSN-1792: актуализированы источники ПК АУСН и индексы SocratiCode; проверены Jira, GitLab и `categorizer.rules`; подтверждён контракт банковской комиссии для счёта 47422; добавлены пять Kafka-сценариев для маркеров `комис`/`тариф`, негативных случаев и salary-overlap; targeted retest — `5 passed`, полный модуль 4.7.1 — `26 passed`; независимый review — `APPROVE`.
