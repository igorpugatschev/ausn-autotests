# Схема данных БД PostgreSQL - АУСН Интегратор

**Источник:** Atlassian Confluence, Space ausn  
**Страница:** [Структура БД АУСН Интегратор](http://127.0.0.1:8090/pages/viewpage.action?pageId=154829155)  
**Дата выгрузки:** 17.03.2026

---

## ERD Схема

![ERD Core AUSN](http://127.0.0.1:8090/download/attachments/154829155/ERD%20Core%20AUSN.png)

---

## Описание таблиц

### balance_accounts_v2
**Описание:** Налоговые начисления НП

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| taxChargeId | bigint | Идентификатор начисления в ПП АУСН |
| inn | varchar | ИНН налогоплательщика |
| groupTypeCode | varchar | Тип начисления |
| amount | decimal | Сумма начисления |
| dueDate | date | Срок оплаты |
| taxPeriodYear | integer | Год налогового периода |
| taxPeriodMonth | integer | Месяц налогового периода |
| creationDate | timestamp | Дата создания |
| paidSum | decimal | Сумма уплаченная |
| balanceSum | decimal | Остаток к уплате |
| actionIsBuf | integer | Признак проведения в ПП РСБ |
| data | jsonb | Дополнительные данные |

**Статусы:**
- INIT
- PROCESSING
- HAD_ESTIMATION
- HAD_TAX
- COMPLETED
- DENIED

---

### broken_operations
**Описание:** Используется для isimple-интеграций для отслеживания операций, которые приходят от ДБО в битом виде

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| inn | varchar | ИНН налогоплательщика |
| operationData | jsonb | Данные операции |
| errorMessage | text | Сообщение об ошибке |
| created_at | timestamp | Дата создания |

**Статусы:**
- INIT
- PROCESSED

---

### cancel_document
**Описание:** Отмена заявки

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| applicationId | bigint | ID заявки |
| type | varchar | Тип отменяемого процесса |
| inn | varchar | ИНН налогоплательщика |
| cancelRequestDate | timestamp | Дата отмены |
| status | varchar | Статус |

**Статусы:**
- COMPLETED
- FAILED
- PROCESSING
- INIT

---

### change_tax_regime_process
**Описание:** Заявка на смену объекта налогообложения

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| inn | varchar | ИНН налогоплательщика |
| taxObject | varchar | Объект налогообложения |
| updateRequestDate | timestamp | Дата запроса |
| status | varchar | Статус |

**Статусы:**
- COMPLETED
- ERROR
- PROCESSING
- INIT

---

### dates_payment_info
**Описание:** Хранит информацию о дате выплаты в отчете НДФЛ

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| pitReportId | uuid | ID отчета НДФЛ |
| paymentDate | date | Дата выплаты |

---

### dbo_chunks
**Описание:** НП клиенты партнёра передаваемые по чанкам. Временная таблица

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| message_id | uuid | ID сообщения |
| chunkIndex | integer | Номер чанка |
| inn | varchar | ИНН налогоплательщика |
| created_at | timestamp | Дата создания |

---

### dbo_chunks_out_errors
**Описание:** Ошибки в чанках в случае dbo_chunks.state= ERROR

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| message_id | uuid | ID сообщения |
| chunkIndex | integer | Номер чанка |
| errorCode | varchar | Код ошибки |
| errorMessage | text | Сообщение об ошибке |

---

### employees_info
**Описание:** Хранит информацию о сотрудниках в отчете НДФЛ

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| pitReportId | uuid | ID отчета НДФЛ |
| employeeInn | varchar | ИНН сотрудника |
| snils | varchar | СНИЛС |
| lastName | varchar | Фамилия |
| firstName | varchar | Имя |
| patronymic | varchar | Отчество |
| birthDate | date | Дата рождения |
| citizenship | varchar | Гражданство |
| gender | integer | Пол |
| documentTypeCode | varchar | Код типа документа |
| documentNumber | varchar | Серия и номер |
| taxpayerStatus | varchar | Статус налогоплательщика |

---

### ens_balance
**Описание:** Хранение результатов запросов GetENSBalanceRequest

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| inn | varchar | ИНН налогоплательщика |
| saldoEns | decimal | Сальдо ЕНС |
| dateChange | timestamp | Дата изменения |

---

### ens_requisites
**Описание:** Хранение результатов запросов GetENSRequisitesRequest

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| inn | varchar | ИНН налогоплательщика |
| field101 | varchar | Статус плательщика |
| field8 | varchar | Плательщик |
| field61 | varchar | ИНН получателя |
| field103 | varchar | КПП получателя |
| field13 | varchar | Банк получателя |
| field14 | varchar | БИК |
| field15 | varchar | Счет банка |
| field16 | varchar | Получатель |
| field17 | varchar | Казначейский счет |
| field104 | varchar | КБК |
| field105 | varchar | ОКТМО |

---

### fd_report_process
**Описание:** Заявка на получение деталировки ККТ

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| inn | varchar | ИНН налогоплательщика |
| dateFrom | date | Дата от |
| dateTo | date | Дата до |
| kktRegId | varchar | РНМ ККТ |
| status | varchar | Статус |

**Статусы:**
- COMPLETED
- ERROR
- PROCESSING
- INIT

---

### flyway_schema_history
**Описание:** История миграции схемы БД

| Поле | Тип | Описание |
|------|-----|----------|
| installed_rank | int | Порядок установки |
| version | varchar | Версия |
| description | varchar | Описание |
| type | varchar | Тип |
| script | varchar | Скрипт |
| checksum | int | Контрольная сумма |
| installed_by | varchar | Кто установил |
| installed_on | timestamp | Дата установки |
| execution_time | int | Время выполнения |
| success | boolean | Успешно |

---

### message_requests
**Описание:** Сообщения в/от ФНС

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| type | varchar | Тип сообщения |
| inn | varchar | ИНН налогоплательщика |
| requestData | jsonb | Данные запроса |
| responseData | jsonb | Данные ответа |
| status | varchar | Статус |
| created_at | timestamp | Дата создания |
| updated_at | timestamp | Дата обновления |

**Статусы:**
- IN_PROGRESS
- SUCCESS
- ERROR

---

### notification_process
**Описание:** Изменении статуса оповещений НП от ДБО

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| inn | varchar | ИНН налогоплательщика |
| notificationId | varchar | ID оповещения |
| status | varchar | Статус |

**Статусы:**
- INITIAL
- SENT
- FINISHED

---

### notification_requests
**Описание:** Запрос на получение списка оповещений для НП

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| inn | varchar | ИНН налогоплательщика |
| status | varchar | Статус |

**Статусы:**
- INITIAL
- PROCESSING

---

### notifications
**Описание:** Список оповещений для НП

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| inn | varchar | ИНН налогоплательщика |
| messageId | varchar | ID сообщения |
| header | varchar | Заголовок |
| message | text | Сообщение |
| notificationType | varchar | Тип оповещения |
| notificationStatus | varchar | Статус |
| creationDateTime | timestamp | Дата создания |
| lastUpdateDateTime | timestamp | Дата обновления |

---

### operations
**Описание:** Банковские операции

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| traceId | uuid | Идентификатор операции |
| inn | varchar | ИНН налогоплательщика |
| amount | decimal | Сумма |
| docNo | varchar | Номер документа |
| drawDate | date | Дата списания |
| chargeDate | date | Дата зачисления |
| effective_date | date | Дата проведения |
| currencyCode | varchar | Код валюты |
| payerName | varchar | Плательщик |
| payerInn | varchar | ИНН плательщика |
| recipientName | varchar | Получатель |
| recipientInn | varchar | ИНН получателя |
| paymentPurpose | text | Назначение платежа |
| cashFlowDirection | varchar | Направление |
| categorySource | varchar | Источник категоризации |
| status | varchar | Статус |
| data | jsonb | Дополнительные данные |

**Статусы:**
- INIT
- PROCESSING
- FAILED
- FINISHED
- CANCELED

---

### operations_cancel
**Описание:** Отмененные банковские операции

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| operationId | uuid | ID операции |
| inn | varchar | ИНН |
| cancelStatus | varchar | Статус отмены |
| cancelStatusMessage | text | Сообщение |
| cancelStatusUpdatedAt | timestamp | Дата обновления |

**Статусы:**
- CREATED
- SENT
- COMPLETED
- NOT_FOUND
- FINAL_NOT_FOUND
- ALREADY_CANCELED
- FAILED

---

### payments_info
**Описание:** Хранит информацию по выплатам в отчете НДФЛ

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| pitReportId | uuid | ID отчета НДФЛ |
| employeeId | uuid | ID сотрудника |
| paymentAmount | decimal | Сумма выплаты |
| paymentCode | varchar | Код выплаты |
| paymentCalculationMonth | integer | Месяц |
| paymentCalculationYear | integer | Год |

---

### permissions_process
**Описание:** Заявка на изменение группы прав

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| inn | varchar | ИНН налогоплательщика |
| permission | varchar | Группа прав |
| applicationId | uuid | ID заявки |
| status | varchar | Статус |

**Статусы:**
- COMPLETED
- FAILED
- PROCESSING
- DUPLICATED
- INIT

---

### pit_report
**Описание:** Расчёт по сотрудникам (НДФЛ)

| Поле | Тип | Описание |
|------|-----|----------|
| id | uuid | Первичный ключ |
| inn | varchar | ИНН налогоплательщика |
| reportNumber | integer | Номер отчета |
| status | varchar | Статус |
| paymentDate | date | Дата выплаты |
| amount | decimal | Сумма |
| calculatedTaxAmount | decimal | Исчисленный НДФЛ |
| reorganizationInfo | jsonb | Информация о реорганизации |
| created_at | timestamp | Дата создания |
| updated_at | timestamp | Дата обновления |

**Статусы:**
- CREATED
- SENT
- IN_PROGRESS
- SUCCESS
- FAILURE
- PFR_FSS_SUCCESS
- PFR_FSS_FAILED

---

### possibility_taxpayer_process
**Описание:** Заявка на проверку возможности подключения

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| inn | varchar | ИНН налогоплательщика |
| applicationId | uuid | ID заявки |
| status | varchar | Статус |
| expectedRegistrationDate | date | Ожидаемая дата регистрации |
| possibleRegistrationNextMonthDateList | jsonb | Возможные даты следующего месяца |
| possibleRegistrationNextYearDate | date | Возможная дата следующего года |
| taxpayerFnsRegistrationDate | date | Дата регистрации в ФНС |
| successViolations | jsonb | Нарушения |
| refusalToAccept | jsonb | Причины отказа |

**Статусы:**
- COMPLETED
- ERROR
- PROCESSING
- INIT

---

### profiles
**Описание:** Досье НП

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| inn | varchar | ИНН налогоплательщика |
| name | varchar | Наименование |
| kpp | varchar | КПП |
| oktmo | varchar | ОКТМО |
| taxObject | varchar | Объект налогообложения |
| lastName | varchar | Фамилия контактного лица |
| firstName | varchar | Имя контактного лица |
| patronymic | varchar | Отчество |
| phone | varchar | Телефон |
| email | varchar | Email |
| registrationTime | date | Дата постановки на учет |
| unregistrationTime | date | Дата снятия с учета |
| unregistrationReason | varchar | Причина снятия |
| bindPartnerStatus | varchar | Статус привязки партнера |
| bindPartnerDate | timestamp | Дата привязки |
| expectedUnregistrationDate | date | Ожидаемая дата снятия |
| status | varchar | Статус |
| permissions | varchar[] | Группы прав |

**Статусы:**
- AUSN_CLIENT
- IS_NOT_AUSN_CLIENT
- NEW
- INIT

---

### registration_process
**Описание:** Заявка на постановку на учёт

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| applicationId | uuid | ID заявки |
| inn | varchar | ИНН налогоплательщика |
| taxObject | varchar | Объект налогообложения |
| expectedRegisterDate | integer | Ожидаемая дата регистрации |
| registrationExpectedDate | date | Планируемая дата |
| status | varchar | Статус |
| successViolations | jsonb | Нарушения |
| refusalToAccept | jsonb | Причины отказа |

**Статусы:**
- REJECT
- COMPLETED
- ERROR
- PROCESSING
- INIT

---

### shedlock
**Описание:** Сведения о методах, исполняющихся по расписанию

| Поле | Тип | Описание |
|------|-----|----------|
| name | varchar | Имя задачи |
| lock_until | timestamp | До когда заблокировано |
| locked_at | timestamp | Когда заблокировано |
| locked_by | varchar | Кто заблокировал |

---

### tax_charge_history
**Описание:** Хранение результатов истории налоговых начислений

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| inn | varchar | ИНН налогоплательщика |
| taxChargeId | bigint | ID начисления |
| groupTypeCode | varchar | Тип начисления |
| amount | decimal | Сумма |
| dueDate | date | Срок оплаты |
| taxPeriodYear | integer | Год |
| taxPeriodMonth | integer | Месяц |
| creationDate | timestamp | Дата создания |
| paidSum | decimal | Уплачено |
| balanceSum | decimal | Остаток |
| actionIsBuf | integer | Признак проведения в РСБ |
| data | jsonb | Детали расчета |

---

### taxpayer_registry
**Описание:** Список НП, применяющих АУСН, периоды подключения к АУСН

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| inn | varchar | ИНН налогоплательщика |
| status | varchar | Статус |
| actualStartDate | date | Дата начала |
| actualEndDate | date | Дата окончания |

**Статусы:**
- NOT_SENT
- SENT

---

### taxpayer_registry_history
**Описание:** История получения списка НП, применяющих АУСН

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| inn | varchar | ИНН |
| status | varchar | Статус |
| periods | jsonb | Периоды |
| created_at | timestamp | Дата создания |

---

### taxpayer_status
**Описание:** Детальная информация по НП

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| inn | varchar | ИНН налогоплательщика |
| name | varchar | Наименование |
| kpp | varchar | КПП |
| taxObject | varchar | Объект налогообложения |
| oktmo | varchar | ОКТМО |
| lastName | varchar | Фамилия |
| firstName | varchar | Имя |
| patronymic | varchar | Отчество |
| phone | varchar | Телефон |
| email | varchar | Email |
| updateTime | timestamp | Дата обновления |
| status | varchar | Статус |

**Статусы:**
- IN_AUSN
- NOT_IN_AUSN

---

### taxpayers_on_dbo
**Описание:** НП клиенты партнёра

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| inn | varchar | ИНН налогоплательщика |
| created_at | timestamp | Дата создания |

---

### taxpayers_report_chunked_out
**Описание:** Хранение информации об отправленных чанках для контроля доставки

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| message_id | uuid | ID сообщения |
| totalChunks | integer | Всего чанков |
| status | varchar | Статус |

---

### taxpayers_report_chunked_out_data
**Описание:** Хранение информации о содержимом чанка

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| message_id | uuid | ID сообщения |
| chunkIndex | integer | Номер чанка |
| data | jsonb | Данные чанка |

---

### unbind_partner_process
**Описание:** Хранение результатов отвязки партнера

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| inn | varchar | ИНН налогоплательщика |
| applicationId | uuid | ID заявки |
| status | varchar | Статус |
| unregistrationTime | timestamp | Дата отвязки |

---

### unregistration_process
**Описание:** Заявка на снятие с учёта

| Поле | Тип | Описание |
|------|-----|----------|
| id | bigserial | Первичный ключ |
| applicationId | uuid | ID заявки |
| inn | varchar | ИНН налогоплательщика |
| reason | varchar | Причина снятия |
| violationCodes | jsonb | Коды нарушений |
| usnRegister | integer | Переход на УСН |
| eshnRegister | integer | Переход на ЕСХН |
| status | varchar | Статус |
| refusalToAccept | jsonb | Причины отказа |

**Статусы:**
- REJECT
- COMPLETED
- ERROR
- PROCESSING
- INIT

---

## Индексы

### Основные индексы

```sql
-- Индексы для таблицы operations
CREATE INDEX idx_operations_inn ON operations(inn);
CREATE INDEX idx_operations_traceId ON operations(traceId);
CREATE INDEX idx_operations_effective_date ON operations(effective_date);
CREATE INDEX idx_operations_status ON operations(status);

-- Индексы для таблицы profiles
CREATE INDEX idx_profiles_inn ON profiles(inn);
CREATE INDEX idx_profiles_status ON profiles(status);

-- Индексы для таблицы pit_report
CREATE INDEX idx_pit_report_inn ON pit_report(inn);
CREATE INDEX idx_pit_report_status ON pit_report(status);

-- Индексы для таблицы balance_accounts_v2
CREATE INDEX idx_balance_accounts_v2_inn ON balance_accounts_v2(inn);
CREATE INDEX idx_balance_accounts_v2_taxPeriod ON balance_accounts_v2(taxPeriodYear, taxPeriodMonth);

-- Индексы для таблицы tax_charge_history
CREATE INDEX idx_tax_charge_history_inn ON tax_charge_history(inn);
CREATE INDEX idx_tax_charge_history_taxPeriod ON tax_charge_history(taxPeriodYear, taxPeriodMonth);
```

---

## Связи между таблицами

```
profiles (1) ──────< operations (N)
    │
    ├──────< pit_report (N)
    │
    ├──────< balance_accounts_v2 (N)
    │
    ├──────< tax_charge_history (N)
    │
    ├──────< registration_process (N)
    │
    ├──────< unregistration_process (N)
    │
    ├──────< possibility_taxpayer_process (N)
    │
    └──────< permissions_process (N)

pit_report (1) ──────< employees_info (N)
pit_report (1) ──────< payments_info (N)
pit_report (1) ──────< dates_payment_info (N)
```

---

**Примечание:** Схема БД может изменяться в процессе разработки. Актуальную версию смотрите в Confluence.
