# [Предварительно] Unsupported POST /api/v1/taxpayer возвращает 500 вместо 405

## Статус

Предварительный баг-репорт. Требуется ручное воспроизведение и проверка дубля/статуса в Atlassian перед созданием Jira.

Проверка дублей и статусов Jira недоступна: MCP Atlassian завершает handshake с ошибкой. До восстановления MCP и проверки Atlassian этот документ нельзя считать подтвержденным дефектом или основанием для автоматического создания Jira.

## Окружение

- Стенд: QA.
- Base URL front-module: Postman-переменная `{{front_url}}`.
- Дата наблюдения: 2026-07-14.

## Предусловия

1. Postman-переменная `{{auth_token_ip}}` содержит актуальный токен зарегистрированного ИП.
2. `GET {{front_url}}/api/v1/auth` с этим токеном возвращает `200 OK`.

Не помещать значение токена в отчет, логи или примеры запросов.

## Ручное воспроизведение в Postman

### 1. Переменные окружения

Создать переменные:

| Переменная | Значение |
|---|---|
| `front_url` | URL QA front-module без завершающего `/` |
| `auth_token_ip` | Актуальный bearer-токен зарегистрированного ИП |

### 2. Проверка авторизации

- Method: `GET`
- URL: `{{front_url}}/api/v1/auth`
- Header: `Authorization: Bearer {{auth_token_ip}}`

Ожидаемый результат: `200 OK`.

Если precheck не вернул `200`, дальнейший сценарий не выполнять: сначала обновить токен или проверить доступность стенда.

### 3. Воспроизведение

- Method: `POST`
- URL: `{{front_url}}/api/v1/taxpayer`
- Headers:
  - `Authorization: Bearer {{auth_token_ip}}`
  - `Content-Type: application/json`
- Body, режим `raw` / `JSON`:

```json
{}
```

## Ожидаемый результат

- HTTP status: `405 Method Not Allowed`.
- Header `Allow` содержит поддерживаемые методы `GET, PUT`.
- Запрос не изменяет данные налогоплательщика.

## Фактический результат

- HTTP status: `500 Internal Server Error`.
- Header `Allow` отсутствует.
- Body:

```json
{"message":"Внутренняя ошибка сервера"}
```

## Evidence

Graylog, `2026-07-14T05:57:07.410Z`, `traceId=6a660fa5be7cfd75524f4c8f2fbf963a`:

- Spring формирует `HttpRequestMethodNotSupportedException` для неподдерживаемого `POST`.
- Исключение перехватывается generic-обработчиком `Throwable`, который преобразует его в ответ `500`.

Секреты и bearer-токен в evidence не включены.

## Источник контракта

- `C:\work\ausn\ausn-front-module\src\main\kotlin\se\exampleorg\ausn\front\controllers\taxpayer\TaxpayerController.kt`: контроллер имеет общий mapping `/api/v1/taxpayer` и только обработчики `GET` и `PUT` (строки 25, 36, 54).
- `C:\work\ausn\ausn-front-module\src\main\kotlin\se\exampleorg\ausn\front\controllers\advice\GlobalExceptionHandler.kt`: отсутствует отдельный обработчик `HttpRequestMethodNotSupportedException`; generic `@ExceptionHandler(Throwable::class)` находится на строках 220-222.

## Влияние

Клиент получает ложный сигнал о внутреннем сбое сервиса вместо корректного ответа о неподдерживаемом HTTP-методе. Это ухудшает диагностику интеграций и может создавать некорректные алерты по 5xx.

## Предполагаемое исправление

Добавить обработку `HttpRequestMethodNotSupportedException` с ответом `405 Method Not Allowed` и корректным заголовком `Allow`, либо позволить стандартному Spring MVC handler сформировать этот ответ. После исправления проверить, что generic `Throwable` больше не преобразует данное исключение в `500`.

Предполагаемое исправление не является финальным решением до ручного подтверждения сценария и проверки дубликатов/статусов в Atlassian.
