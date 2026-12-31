# Postman Regression Investigation

Итоговый результат Newman не обновлялся в рамках этой правки. Актуальный итог нужно зафиксировать после следующего Newman-прогона.

## Наблюдения и причины

- `no auth` сценарии зависят от очистки поля `auth_token` в pre-request.
- `admin_auth_token` подставляется runner-ом Newman и зависит от актуального environment.
- Значения `dict(CONST)`, `.copy()`, `_now_iso()` и tuple-assign синхронизированы с pytest.
- Переменная `inn_unregistered_ip` добавлена в Postman environment.
- Для pytest `_skip_if_not_deployed` Postman-коллекции допускают `404`.

## Оставшиеся расхождения

Эти проверки требуют отдельного анализа контракта или состояния стенда, если не изменится поведение сервиса:

- `api_admin_bank_rights.postman_collection.json` / `Restart unknown inn`: expected [ 404 ] to include 409
- `api_message_requests_response.postman_collection.json` / `Response body after success`: expected [ 200, 400, 409 ] to include 404
- `api_message_requests_response.postman_collection.json` / `Response body after error`: expected [ 200 ] to include 404
- `api_message_requests_response.postman_collection.json` / `Permissions sent without validation`: expected [ 200, 400, 409 ] to include 404
- `api_role_permissions.postman_collection.json` / `Bound bank possibility check`: expected [ 200, 409 ] to include 400
- `api_role_permissions.postman_collection.json` / `Ex bank possibility check`: expected [ 200, 409 ] to include 400
- `api_uc02_possibility_check.postman_collection.json` / `Possibility check response time ip`: expected [ 200 ] to include 409
- `api_uc02_possibility_check.postman_collection.json` / `Possibility check response time ul`: expected [ 200 ] to include 409
- `api_uc03_registration.postman_collection.json` / `Registration expected date 2027 uses registration expected date`: expected [ 200, 409 ] to include 400
- `api_uc03_registration.postman_collection.json` / `Registration response structure`: expected [ 200 ] to include 400
- `api_uc03_registration.postman_collection.json` / `Registration response time`: expected [ 200 ] to include 400
- `api_uc04_cancel_application.postman_collection.json` / `Cancel response structure`: expected [ 200 ] to include 404
- `api_uc04_cancel_application.postman_collection.json` / `Cancel response time`: expected [ 200 ] to include 404
- `api_uc04_cancel_application.postman_collection.json` / `Cancel content type`: expected [ 200, 400, 409 ] to include 404
- `api_uc06_notifications.postman_collection.json` / `Update status invalid value`: expected [ 400, 404 ] to include 200
- `api_uc0_landing.postman_collection.json` / `Application item structure`: expected [ 405 ] to include 200
- `api_uc10_kkt_details.postman_collection.json` / `Duplicate request returns existing or 409`: expected [ 200, 409 ] to include 400
- `api_uc10_kkt_details.postman_collection.json` / `Different requests create separate records`: expected [ 200 ] to include 400
- `api_uc11_accruals.postman_collection.json` / `Accrual no aggregates rights`: expected [ 200, 400, 403 ] to include 401
- `api_uc13_14_employees.postman_collection.json` / `Create employee invalid email`: expected [ 400, 422 ] to include 404
- `api_uc13_14_employees.postman_collection.json` / `Create employee invalid inn`: expected [ 400, 422 ] to include 404
- `api_uc13_14_employees.postman_collection.json` / `Create employee invalid snils`: expected [ 400, 422 ] to include 404
- `api_uc13_14_employees.postman_collection.json` / `Create employee invalid gender`: expected [ 400, 422 ] to include 404
- `api_uc15_16_ndfl.postman_collection.json` / `Pit report calculate no employees 400`: expected [ 400, 404, 409 ] to include 200
- `api_uc15_16_ndfl.postman_collection.json` / `Pit report send without calculate`: expected [ 400, 404, 409 ] to include 200
- `api_uc18_profile_edit.postman_collection.json` / `Edit without auth`: expected [ 401, 404, 405 ] to include 409
- `api_uc19_unregistration.postman_collection.json` / `Unregistration response time`: expected [ 200 ] to include 400
- `tooling_tooling_controller.postman_collection.json` / `Force unbind partner request success`: expected [ 200, 404 ] to include 400
- `tooling_tooling_controller.postman_collection.json` / `Force unbind partner not ausn client bind without fns request`: expected [ 200, 404 ] to include 400
- `tooling_tooling_controller.postman_collection.json` / `Force unbind partner request no auth`: expected [ 401 ] to include 400

## Выводы

- `api_admin_bank_rights`: pytest уже учитывает, что `409` вместо ожидаемого `404` для restart неизвестного ИНН может быть валидным поведением стенда.
- `api_message_requests_response` и tooling: tooling endpoint может возвращать `404`; pytest покрывает этот вариант через skip/diagnostic-логику.
- `manual_unbind_*`: нет стабильной runtime-подготовки данных; pytest fixture содержит skip-ветку, Postman требует ручной подготовки стенда.
- `registration`, `KKT`, `employee`, `NDFL`, `profile/unregistration`: часть расхождений зависит от доступности сервисов и состояния тестовых данных; перед обновлением expected statuses нужно сверить контракт и стенд.
