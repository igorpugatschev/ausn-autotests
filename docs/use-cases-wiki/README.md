# Документация системного анализа АУСН

Данная директория содержит полную документацию Use Case из системы Atlassian Confluence.

**Источник:** Atlassian Confluence, Space ausn (ПК АУСН)  
**Дата выгрузки:** 17.03.2026  
**URL Confluence:** http://127.0.0.1:8090

---

## Классификация Use Case по статусу регистрации налогоплательщика

### 🔴 Для НЕ зарегистрированных на АУСН налогоплательщиков

| № | Название Use Case | Страница | Статус |
|---|-------------------|----------|--------|
| UC-0 | Просмотр лендинг-страницы АУСН | [0-use-case.md](./0-use-case.md) | ✅ |
| UC-2 | Проверка возможности на постановку АУСН | [2-use-case.md](./2-use-case.md) | ✅ |
| UC-3 | Регистрация на АУСН | [3-use-case.md](./3-use-case.md) | ✅ |
| UC-4 | Отмена заявки на регистрацию на АУСН | [4-use-case.md](./4-use-case.md) | ✅ |

### 🟢 Для зарегистрированных на АУСН налогоплательщиков

| № | Название Use Case | Страница | Статус |
|---|-------------------|----------|--------|
| UC-1 | Просмотр дашборда (Главная страница) | [1-use-case.md](./1-use-case.md) | ✅ |
| UC-5 | Просмотр сообщений | [5-use-case.md](./5-use-case.md) | ✅ |
| UC-6 | Просмотр и управление уведомлениями | [6-use-case.md](./6-use-case.md) | ✅ |
| UC-7 | Управление операциями (Просмотр доходов и расходов) | [7-use-case.md](./7-use-case.md) | ✅ |
| UC-8 | Редактирование разметки операции | [8-use-case.md](./8-use-case.md) | ✅ |
| UC-10 | Запрос детализации расчетов и просмотр отчетов | [10-use-case.md](./10-use-case.md) | ✅ |
| UC-11 | Просмотр начислений | [11-use-case.md](./11-use-case.md) | ✅ |
| UC-12 | Формирование платежа на пополнение ЕНС и оплаты ОСС | [12-use-case.md](./12-use-case.md) | ✅ |
| UC-13 | Просмотр списка сотрудников | [13-use-case.md](./13-use-case.md) | ✅ |
| UC-14 | Добавление нового сотрудника | [13-use-case.md](./13-use-case.md) | ✅ |
| UC-15 | Просмотр расчетов НДФЛ | [15-use-case.md](./15-use-case.md) | ✅ |
| UC-16 | Заполнение и отправка расчёта НДФЛ (с автоматическим расчетом) | [15-use-case.md](./15-use-case.md) | ✅ |
| UC-16.1 | Аннулирование отчёта НДФЛ | [15-use-case.md](./15-use-case.md) | ✅ |
| UC-17 | Просмотр профиля налогоплательщика | [17-use-case.md](./17-use-case.md) | ✅ |
| UC-18 | Редактирование детальной информации НП | [18-use-case.md](./18-use-case.md) | ✅ |
| UC-19 | Снятие с учёта АУСН | [19-use-case.md](./19-use-case.md) | ✅ |
| UC-20 | Смена объекта налогообложения | [20-use-case.md](./20-use-case.md) | ✅ |
| UC-21 | Просмотр информации о партнёре | [21-use-case.md](./21-use-case.md) | ✅ |
| UC-22 | Изменение группы прав информационного партнёра | [22-use-case.md](./22-use-case.md) | ✅ |
| UC-23.1 | Отвязка от информационного партнера | [23-use-case.md](./23-use-case.md) | ✅ |
| UC-24 | Использование раздела "Помощь" | [24-use-case.md](./24-use-case.md) | ✅ |

---

## API Контракты

Полная документация API контрактов системы АУСН.

| Раздел | End-point | Страница |
|--------|-----------|----------|
| Проверка возможности постановки на АУСН | POST /api/v1/application/possibility_check | [api-contracts.md](./api-contracts.md#2-проверка-возможности-постановки-на-аусн) |
| Регистрация на АУСН | POST /api/v1/application/registration | [api-contracts.md](./api-contracts.md#3-регистрация-на-аусн) |
| Отмена заявки | POST /api/v1/application/{id}/cancel_document | [api-contracts.md](./api-contracts.md#4-отмена-заявки) |
| Просмотр сообщений | GET /api/v1/notification | [api-contracts.md](./api-contracts.md#5-сообщения-и-оповещения) |
| Просмотр уведомлений | GET /api/v1/application | [api-contracts.md](./api-contracts.md#6-уведомления) |
| Операции (список) | GET /api/v1/operation | [api-contracts.md](./api-contracts.md#7-операции) |
| Дашборд (баланс, доходы/расходы) | GET /api/v1/accrual/* | [api-contracts.md](./api-contracts.md#1-дашборд-и-балансы) |
| Начисления (баланс, история) | GET /api/v1/accrual/balance, /history | [api-contracts.md](./api-contracts.md#11-начисления) |
| Сотрудники | GET/POST/PUT/DELETE /api/v1/employee | [api-contracts.md](./api-contracts.md#13-сотрудники) |
| НДФЛ отчеты | GET/POST/DELETE /api/v1/pit-report | [api-contracts.md](./api-contracts.md#15-16-ндфл) |
| Профиль НП | GET/PUT /api/v1/taxpayer | [api-contracts.md](./api-contracts.md#17-профиль-налогоплательщика) |
| Снятие с учёта | POST /api/v1/application/unregistration | [api-contracts.md](./api-contracts.md#19-снятие-с-учёта-аусн) |
| Смена объекта налогообложения | POST /api/v1/application/change-tax-regime | [api-contracts.md](./api-contracts.md#20-смена-объекта-налогообложения) |
| Изменение группы прав | POST /api/v1/application/change_permission_request | [api-contracts.md](./api-contracts.md#22-изменение-группы-прав) |
| Отвязка от партнера | POST /api/v1/application/unbind-partner | [api-contracts.md](./api-contracts.md#23-отвязка-от-информационного-партнера) |
| Авторизация | GET/POST /api/v1/auth | [api-contracts.md](./api-contracts.md#25-авторизация) |

---

## Схема данных БД PostgreSQL

Документация структуры базы данных АУСН Интегратор.

| Файл | Описание |
|------|----------|
| [data-schema.md](./data-schema.md) | Полная схема БД с описанием таблиц и сущностей |

---

## Архитектура системы

Документация архитектурных решений и схем взаимодействия модулей.

| Файл | Описание |
|------|----------|
| [architecture.md](./architecture.md) | Архитектурные схемы, Kafka-топики, взаимодействие модулей |

---

## Сообщения Kafka

Полная документация по сообщениям для взаимодействия с АУСН-Интегратор.

| Тип сообщения | Направление | Топик | Описание |
|---------------|-------------|-------|----------|
| TAXPAYERS_ON_DBO | ДБО → Интегратор | ausn.taxpayers-report-in | Список НП в ДБО |
| TAXPAYERS_ON_DBO_CHUNKED | ДБО → Интегратор | ausn.taxpayers-on-dbo-chunked-in | Список НП чанками |
| REGISTERED_TAXPAYERS_REPORT | Интегратор → ДБО | ausn.taxpayers-report-out | Список НП на АУСН |
| REGISTRATION_APPLICATION | ДБО → Интегратор | ausn.registration-in | Заявка на регистрацию |
| REGISTRATION_RESULT | Интегратор → ДБО | ausn.registration-out | Результат регистрации |
| UNREGISTRATION | ДБО → Интегратор | ausn.unregistration-in | Снятие с учёта |
| UNREGISTRATION_STATUS | Интегратор → ДБО | ausn.unregistration-out | Статус снятия |
| OPERATION | ДБО → Интегратор | operation-categorizer.operation-in | Разметка операций |
| CATEGORIZED_OPERATION | Интегратор → ДБО | operation-categorizer.operation-out | Результат категоризации |
| PIT_REPORT | ДБО → Интегратор | ausn.pit-report-in | Отчёт НДФЛ |
| PIT_REPORT_RESULT | Интегратор → ДБО | ausn.pit-report-out | Результат НДФЛ |
| NOTIFICATIONS | Интегратор → ДБО | ausn.notifications-out | Оповещения НП |

---

## Примечания

### Группы прав доступа

| Группа | Описание |
|--------|----------|
| DEFAULT | Группа прав по умолчанию (присутствует всегда) |
| AGGREGATES | Расширенная группа на просмотр агрегатов (включает DEFAULT) |
| TAXES | Максимальная группа прав, включающая право получать реквизиты на уплату налога и страховых взносов ОСС (включает DEFAULT и AGGREGATES) |

### Статусы заявок

| Статус | Описание |
|--------|----------|
| INIT / IN_PROGRESS | Заявка в обработке |
| PROCESSING | В процессе обработки |
| COMPLETED / SUCCESS | Успешно выполнено |
| ERROR / FAILED | Ошибка выполнения |
| CANCELLED | Отменено |

### Объекты налогообложения

| Код | Описание |
|-----|----------|
| INCOME | Доходы (6%) |
| INCOME_MINUS_EXPENSES | Доходы, уменьшенные на величину расходов (15%) |

---

**Документация актуальна на дату выгрузки. Для получения последней версии обращайтесь к Atlassian Confluence.**
