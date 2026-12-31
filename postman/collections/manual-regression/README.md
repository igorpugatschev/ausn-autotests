# AUSN Manual Regression Postman Collections

Полный ручной слой Postman для pytest-сценариев `tests/api`, `tests/tooling` и `tests/kafka`.

## Покрытие

- Всего test-cases: 722
- HTTP test-cases: 398
- Kafka/Redpanda test-cases: 283
- Manual/DB verification items: 41
- Коллекций: 136

## Что входит в каждый test-case

- Отдельный Postman request на каждый pytest test-case.
- Тестовые данные: URL, query/body/header values, fixtures/env variables, payload/params/topic/rule data.
- Ожидаемые результаты: HTTP statuses и список pytest assertions.
- Автопроверки: статус, response time, JSON-validity, диагностические поля ошибок; для Manual/DB items - проверка наличия тестовых данных и expected assertions.

## Best practices Postman

Реализовано по рекомендациям Postman API Test Automation: понятные бизнес-названия запросов, realistic example data, проверки happy/error paths, описания business rules, environment variables, запуск через Collection Runner/Postman CLI/Newman.

## Запуск

1. Импортировать `postman/AUSN_Full_Test_Environment.postman_environment.json`.
2. Импортировать `_INDEX.postman_collection.json` или нужную коллекцию из этого каталога.
3. Проверить переменные `base_url`, `admin_url`, `redpanda_url`, `auth_token*`, `inn*`, `begin_date`, `end_date`.
4. Запускать отдельные папки/запросы вручную или через Collection Runner.

## Ограничения

Manual/DB verification items созданы для pytest-сценариев без прямого HTTP/Kafka request. Они включены, чтобы пользователь видел все тест-кейсы, тестовые данные и ожидаемые проверки. Фактическую DB часть нужно выполнять по описанию или через профильный tooling/DB доступ.
