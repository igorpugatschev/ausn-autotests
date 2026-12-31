# Некорректная обработка невалидного `taxDocDate`

Источник контракта: OpenAPI `admin-backend` — `body.paymentDocument.taxDocDate` допускает `null` либо дату формата ISO `YYYY-MM-DD`.

## Сценарий: `taxDocDate = "0"`

| Поле | Значение |
| --- | --- |
| Тестовые данные | Временная операция front-module с `taxDocDate = "0"` и уникальным `trace_id`. |
| Шаги | Создать операцию, вызвать `GET /api/v1/operation/{id}`, затем прочитать `body.paymentDocument.taxDocDate`. |
| Ожидаемый результат | HTTP 200; `taxDocDate` равен `null` либо ISO-дате `YYYY-MM-DD`. |
| Фактический результат | HTTP 500, тело `{"message":"Внутренняя ошибка сервера"}`; чтение `taxDocDate` не выполнено. |
| Результат | FAIL. |

## Сценарий: `taxDocDate = "unparsable_string"`

| Поле | Значение |
| --- | --- |
| Тестовые данные | Временная операция front-module с `taxDocDate = "unparsable_string"` и уникальным `trace_id`. |
| Шаги | Создать операцию, вызвать `GET /api/v1/operation/{id}`, затем прочитать `body.paymentDocument.taxDocDate`. |
| Ожидаемый результат | HTTP 200; `taxDocDate` равен `null` либо ISO-дате `YYYY-MM-DD`. |
| Фактический результат | HTTP 500, тело `{"message":"Внутренняя ошибка сервера"}`; чтение `taxDocDate` не выполнено. |
| Результат | FAIL. |

## Дополнительно

### Post-fix retest 2026-07-21

- В актуальных исходниках `ausn-front-module`, merge `54839dd`, значения `"0"` и `"unparsable_string"` преобразуются в `null`.
- Первые post-fix запуски были заблокированы ошибками тестовых данных: устаревшим `status='ACCEPTED'`, затем отсутствующим `cash_flow_direction`. Graylog показал соответствующие исключения до выполнения нормализатора; эти HTTP 500 не являются доказательством дефекта `taxDocDate`.
- После исправления fixture выполнен свежий реальный повторный запуск: **2 PASS** за 17.21 s; очистка каждой временной записи подтверждена SQL-проверкой.
- Для обоих значений API вернул HTTP 200 и `body.paymentDocument.taxDocDate: null`.
- Статус: исправление подтверждено, дефект закрыт по post-fix retest.

- После прогона cleanup подтверждён запросом `SELECT count(*) FROM operations WHERE trace_id LIKE 'qa-tax-doc-date-%'`: `0`.
- Jira и GitLab не публиковались.
- Условная ветка XFAIL удалена; регрессионный сценарий теперь строго ожидает `null`.
