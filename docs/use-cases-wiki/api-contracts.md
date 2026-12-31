# API Контракты АУСН

**Источник:** Atlassian Confluence, Space ausn  
**Дата выгрузки:** 17.03.2026

**Общее условие:** Для всех запросов, где требуется ИНН налогоплательщика, `ownerInn` извлекается из JWT-токена, переданного в заголовке `Authorization`.

---

## Оглавление

1. [Дашборд и балансы](#1-дашборд-и-балансы)
2. [Проверка возможности постановки на АУСН](#2-проверка-возможности-постановки-на-аусн)
3. [Регистрация на АУСН](#3-регистрация-на-аусн)
4. [Отмена заявки](#4-отмена-заявки)
5. [Сообщения и оповещения](#5-сообщения-и-оповещения)
6. [Уведомления](#6-уведомления)
7. [Операции](#7-операции)
8. [Начисления](#11-начисления)
9. [Сотрудники](#13-сотрудники)
10. [НДФЛ](#15-16-ндфл)
11. [Профиль налогоплательщика](#17-профиль-налогоплательщика)
12. [Снятие с учёта АУСН](#19-снятие-с-учёта-аусн)
13. [Смена объекта налогообложения](#20-смена-объекта-налогообложения)
14. [Изменение группы прав](#22-изменение-группы-прав)
15. [Отвязка от информационного партнера](#23-отвязка-от-информационного-партнера)
16. [Авторизация](#25-авторизация)

---

## 1. Дашборд и балансы

### GET /api/v1/operation/recent

**Описание:** Последние операции для дашборда

**Запрос:**

| Поле | Тип | Обязательность | Описание |
|------|-----|----------------|----------|
| page | Short | нет | Номер страницы |
| pageSize | Short | нет | Размер страницы |

**Ответ:**

| № | Поле | Тип | Описание |
|---|------|-----|----------|
| 1 | content | Array | Список операций |
| 1.1 | date | Date | Дата операции |
| 1.2 | counterparty | String | Контрагент |
| 1.3 | amount | Decimal | Сумма |
| 1.4 | paymentPurpose | String | Назначение платежа |
| 1.5 | docNo | String | Номер документа |
| 2 | pageSize | Short | Размер страницы |
| 3 | page | Short | Номер страницы |

---

### GET /api/v1/accrual/ens

**Описание:** Баланс ЕНС

**Ответ:**

| № | Поле | Тип | Описание | Источник |
|---|------|-----|----------|----------|
| 1 | balance | Decimal | Сальдо ЕНС (0 или отрицательное) | ENS_BALANCE |
| 2 | date | DateTime | Дата изменения | ENS_BALANCE |

---

### GET /api/v1/accrual/oss

**Описание:** Баланс ОСС

**Ответ:**

| № | Поле | Тип | Описание |
|---|------|-----|----------|
| 1 | balance | Decimal | Сальдо ОСС |
| 2 | date | DateTime | Дата изменения |

---

### GET /api/v1/accrual/income-sums

**Описание:** Доходы/расходы для дашборда

**Ответ:**

| № | Поле | Тип | Описание |
|---|------|-----|----------|
| 1 | month | Short | Месяц отчета |
| 2 | year | Integer | Год отчета |
| 3 | totalIncomeBankSum | Decimal | Доходы от партнеров |
| 4 | totalExpensesBankSum | Decimal | Расходы от партнеров |
| 5 | totalIncomeKKTSum | Decimal | Доходы от ККТ |
| 6 | totalExpensesKKTSum | Decimal | Расходы от ККТ |

---

## 2. Проверка возможности постановки на АУСН

### POST /api/v1/application/possibility-check

**Запрос:**

| Поле | Тип | Обязательность | Описание |
|------|-----|----------------|----------|
| inn | String | да | ИНН НП |
| ipInformation | IPInformation | нет | Информация о ИП |
| ulInformation | UlInformation | нет | Информация о ЮЛ |

**IPInformation:**

| Поле | Тип | Описание |
|------|-----|----------|
| lastName | string | Фамилия ИП |
| firstName | string | Имя ИП |
| middleName | string | Отчество ИП |

**UlInformation:**

| Поле | Тип | Описание |
|------|-----|----------|
| kpp | string | КПП организации |
| organizationName | string | Название организации |

**Ответ (200):**

| Поле | Тип | Описание |
|------|-----|----------|
| uuid | String | ID заявки (UUID) |

**Статусы:**

| Код | Описание |
|-----|----------|
| 200 | Заявка создана (возвращает UUID) |
| 400 | Ошибка валидации |
| 401 | Не авторизован |
| 409 | Заявка уже в обработке |
| 422 | Ошибка валидации (пустое тело) |

---

## 3. Регистрация на АУСН

### POST /api/v1/application/registration

**Запрос:**

| Поле | Тип | Обязательность | Описание |
|------|-----|----------------|----------|
| inn | string | да | ИНН налогоплательщика |
| contactPersonLastName | string | да (ЮЛ) | Фамилия контактного лица |
| contactPersonFirstName | string | да (ЮЛ) | Имя контактного лица |
| contactPersonPatronymic | string | да (ЮЛ) | Отчество контактного лица |
| contactPersonPhone | string | нет | Телефон |
| contactPersonEmail | string | нет | Email |
| registrationRequestDate | datetime | да | Дата подачи заявки |
| expectedRegisterDate | Integer | да | Ожидаемая дата (1, 2, 3) |
| registrationExpectedDate | Date | нет | Планируемая дата |
| taxObject | string | да | INCOME / INCOME_MINUS_EXPENSES |
| permissionGroupsList | String[] | нет | Группы прав |
| ieInfo | IEInfo | да (ИП) | Информация о ИП |
| leInfo | LEInfo | да (ЮЛ) | Информация о ЮЛ |

**IEInfo:**

| Поле | Тип | Описание |
|------|-----|----------|
| lastName | string | Фамилия ИП |
| firstName | string | Имя ИП |
| middleName | string | Отчество ИП |

**LEInfo:**

| Поле | Тип | Описание |
|------|-----|----------|
| kpp | string | КПП |
| organizationName | string | Название организации |

**Успешный ответ:**

| Поле | Тип | Описание |
|------|-----|----------|
| uuid | String | ID заявки |

---

### GET /api/v1/dictionary/plan_date_calendar

**Описание:** Получение возможных дат постановки на АУСН

**Ответ:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1 | result | result[] | Массив дат |

**result[]:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1.2 | date | string($date) | Дата в формате yyyy-MM-dd |

---

## 4. Отмена заявки

### POST /api/v1/application/{id}/cancel_document

**Заголовок:** Authorization: Bearer XXX

**Запрос:**

| Поле | Тип | Обязательность | Описание |
|------|-----|----------------|----------|
| type | String | да | REGISTRATION / UNREGISTRATION / CHANGE_TAX_REGIME |
| cancelRequestDate | DateTime | да | Дата отмены |

**Ответ:**

| Поле | Тип | Описание |
|------|-----|----------|
| uuid | String | ID заявки |

---

## 5. Сообщения и оповещения

### GET /api/v1/notification

**Запрос:**

| № | Название | Тип | Обязательность | Описание |
|---|----------|-----|----------------|----------|
| 1 | status | string | нет | UNACKNOWLEDGED / ACKNOWLEDGED |
| 2 | dateFrom | string($date) | нет | Левая граница |
| 3 | dateTo | string($date) | нет | Правая граница |
| 4 | page | integer | нет | Номер страницы (1) |
| 5 | pageSize | integer | нет | Размер (20) |

**Ответ:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1 | totalPages | integer | Всего страниц |
| 2 | pageSize | integer | Размер страницы |
| 3 | currentPage | integer | Текущая страница |
| 4 | content | array | Список сообщений |

**content[]:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 4.1 | id | string | ID сообщения |
| 4.2 | sender | string | "ФНС России" |
| 4.3 | title | string | Заголовок |
| 4.4 | status | string | UNACKNOWLEDGED / ACKNOWLEDGED |
| 4.5 | receivedAt | datetime | Дата получения |

---

### GET /api/v1/notification/{notificationId}

**Запрос:**

| № | Название | Тип | Обязательность | Описание |
|---|----------|-----|----------------|----------|
| 1 | notificationId | string (UUID) | да | ID сообщения |

**Ответ:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1 | id | string | ID сообщения |
| 2 | sender | string | Отправитель |
| 3 | status | string | Статус |
| 4 | title | string | Заголовок |
| 5 | receivedAt | datetime | Дата получения |
| 6 | message | string | Полный текст |

---

### PUT /api/v1/notification/{notificationId}/status/{status}

**Описание:** Отметка сообщения как прочитанного

---

## 6. Уведомления

### GET /api/v1/application

**Запрос:**

| № | Параметр | Тип | Обязательность | Описание |
|---|----------|-----|----------------|----------|
| 1 | dateFrom | string($date) | нет | Дата от |
| 2 | dateTo | string($date) | нет | Дата до |
| 3 | page | integer | нет | Номер страницы (0) |
| 4 | pageSize | integer | нет | Размер (20) |

**Ответ:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1 | totalPages | integer | Всего страниц |
| 2 | totalItems | integer | Всего уведомлений |
| 3 | currentPage | integer | Текущая страница |
| 4 | content | array | Список уведомлений |

**content[]:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 4.1 | id | UUID | ID уведомления |
| 4.2 | type | string (enum) | Тип уведомления |
| 4.3 | createdAt | date | Дата подачи |
| 4.4 | status | string | ERROR / SUCCESS / PROCESSING / CANCELLED |

**Типы уведомлений:**
- REGISTRATION_APPLICATION
- POSSIBILITY_TAXPAYER
- UNREGISTRATION
- CHANGE_TAX_REGIME
- CANCEL_REGISTRATION
- CANCEL_UNREGISTRATION
- CANCEL_TAX_REGIME
- CHANGE_PERMISSION
- UNBOUND_PARTNER
- CONTACT_PERSON_INFO_UPDATE

---

### GET /api/v1/application/{applicationId}

**Ответ:**

| № | Поле | Тип | Описание |
|---|------|-----|----------|
| 1 | id | UUID | ID уведомления |
| 3 | type | string | Тип |
| 4 | status | string | Статус |
| 5 | createdAt | string | Дата подачи |
| 6 | expectedRegistrationDate | Date | Дата ближайшей постановки |
| 7 | possibleRegistrationNextMonthDateList | Date[] | Возможные даты |
| 8 | possibleRegistrationNextYearDate | Date? | Дата следующего года |
| 9 | successViolations | array | Нарушения |
| 10 | refusalToAccept | array | Причины отказа |
| 11 | cancelable | boolean | Можно ли отменить |
| 12 | cancellation | object | Информация об отмене |
| 13 | integratorErrors | array | Ошибки интегратора |

---

## 7. Операции

### GET /api/v1/operation

**Входные параметры:**

| № | Название | Тип | Обязательность | Описание |
|---|----------|-----|----------------|----------|
| 1 | cashFlowDirection | string(enum) | да | INCOMING / OUTGOING |
| 2 | startDate | date | нет | Дата от |
| 3 | endDate | date | нет | Дата до |
| 4 | sortBy | string | да | drawDate / chargeDate |
| 5 | sortOrder | string | да | ASC / DESC |
| 6 | page | Integer | да | Номер страницы (0) |
| 7 | pageSize | Integer | да | Размер (20) |

**Выходные параметры:**

| № | Поле | Тип | Описание |
|---|------|-----|----------|
| 1 | content | array | Операции |
| 1.1 | operationId | string($uuid) | ID операции |
| 1.2 | traceId | string($uuid) | ID трассировки |
| 1.3 | docNo | string | Номер документа |
| 1.4 | paymentPurpose | string | Назначение платежа |
| 1.5 | paymentSide | object | Информация о платеже |
| 2.4.1 | taxBaseCode | string[] | Код признака (1-5) |
| 2.4.2 | chargeDate | instant | Дата зачисления |
| 2.4.3 | drawDate | instant | Дата списания |
| 2.5 | amount | number | Сумма |
| 2.6 | categorySource | string | Источник разметки |
| 2.7 | operationStatus | String | OK / IN_PROGRESS / ERROR |
| 2.8 | statusMessage | String | Описание ошибки |
| 2.9 | operationCancelStatus | String | Статус отмены |
| 2.10 | canBeEdited | boolean | Можно редактировать |
| 3 | currentPage | integer | Текущая страница |
| 4 | pageSize | integer | Размер |
| 5 | totalPages | integer | Всего страниц |

---

### GET /api/v1/operation/{operationId}

**Входные параметры:**

| № | Название | Тип | Обязательность | Описание |
|---|----------|-----|----------------|----------|
| 1 | operationId | String | Да | ID операции |

**Выходные параметры:**

| № | Поле | Тип | Описание |
|---|------|-----|----------|
| 1 | operationId | string(uuid) | ID операции |
| 2 | traceId | string | ID трассировки |
| 3 | canBeEdited | boolean | Можно редактировать |
| 4 | body | object | Информация об операции |
| 4.0 | cashFlowDirection | string(enum) | Направление |
| 4.1 | paymentPurpose | string | Назначение платежа |
| 4.2 | amount | number | Сумма |
| 4.3 | updatedDate | string(date) | Дата изменения |
| 4.4 | categorySource | string(enum) | ACCOUNTING / MANUAL |
| 5 | paymentDocument | object | Налоговый документ |
| 6 | markupItems | array | Разметка |
| 7 | payer | object | Плательщик |
| 8 | recipient | object | Получатель |

---

### GET /api/v1/operation/export

**Описание:** Экспорт операций в файл

**Входные параметры:**

| № | Название | Тип | Обязательность | Описание |
|---|----------|-----|----------------|----------|
| 1 | cashFlowDirection | String | нет | Тип операции |
| 2 | startDate | String($date) | нет | Дата от |
| 3 | endDate | String($date) | нет | Дата до |
| 4 | sortBy | String | да | Сортировка |
| 5 | sortOrder | String | да | Порядок |
| 6 | page | Integer | да | Страница |
| 7 | pageSize | Integer | да | Размер |
| 8 | format | String | нет | CSV / XLS |

**Выход:** Файл в attachment

---

## 11. Начисления

### GET /api/v1/accrual/balance

**Ответ:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1 | ensBalance | EnsBalance{} | Сальдо ЕНС |
| 2 | ossBalance | OssBalance{} | Сальдо ОСС |
| 3 | ensRequisite | ensRequisite{} | Реквизиты ЕНС |
| 4 | ossRequisites | ossRequisites{} | Реквизиты ОСС |

**ensBalance{}:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1.1 | balance | Decimal | Сальдо |
| 1.2 | date | DateTime | Дата изменения |

---

### GET /api/v1/accrual/preliminary

**Описание:** Предварительные начисления

**Ответ:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1 | result | result[] | Начисления по месяцам |

**result[]:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1.1 | taxChargeId | long | ID начисления |
| 1.2 | month | Integer | Месяц |
| 1.3 | year | integer | Год |
| 1.4 | taxAmount | number | Сумма налога |
| 1.5 | details | object{} | Детали |

**details{}:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1.5.1 | effectiveTaxType | integer/enum | 1 - Доходы, 2 - Доходы-Расходы |
| 1.5.2 | taxBaseAmount | number | Налоговая база |
| 1.5.3 | taxRateValue | number | Ставка налога |
| 1.5.4 | taxAmount | number | Сумма налога |
| 1.5.5 | creationDate | string($DateTime) | Время расчета |

---

### GET /api/v1/accrual/history

**Запрос:**

| № | Название | Тип | Обязательность | Описание |
|---|----------|-----|----------------|----------|
| 1 | dateFrom | string($date) | нет | Дата от |
| 2 | dateTo | string($date) | нет | Дата до |
| 3 | page | integer | да | Страница (0) |
| 4 | pageSize | integer | да | Размер (20) |

**Ответ:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1 | content | result[] | Начисления |
| 2 | currentPage | integer | Текущая страница |
| 3 | pageSize | integer | Размер |
| 4 | totalPages | integer | Всего страниц |

**result[]:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1.1 | taxChargeId | string | ID начисления |
| 1.2 | period | String | Отчетный период |
| 1.3 | chargeDate | date | Дата начисления |
| 1.4 | dueDate | date | Срок уплаты |
| 1.5 | amount | decimal | Сумма |
| 1.6 | groupTypeCode | string ($enum) | Тип начисления |

**groupTypeCode:**
- ACCRUED - Налог
- ACCRUED_CORRECTION - Корректировка на увеличение
- REDUCED_CORRECTION - Корректировка на уменьшение

---

### GET /api/v1/accrual/history/{taxChargeId}

**Ответ:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1 | groupTypeCode | String | Тип начисления |
| 2 | amount | Decimal | Сумма |
| 3 | dueDate | Date | Срок оплаты |
| 4 | period | String | Период |
| 5 | creationDate | DateTime | Дата создания |
| 6 | paidSum | Decimal? | Уплачено |
| 7 | balanceSum | Decimal? | Остаток |
| 8 | actionIsBuf | Integer | Признак проведения в РСБ |
| 9 | estimations | estimations{} | Расчет налога |

**estimations{}:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 9.1 | effectiveTaxType | short | 1-Доходы, 2-Доходы-Расходы |
| 9.2 | bankTransactionsAmount | Decimal | Доход по банку |
| 9.3 | kktAmount | Decimal | Доход по ККТ |
| 9.4 | informDocumentAmount | Decimal | Доход по ЛК |
| 9.5 | incomeTaxBaseAmount | Decimal | Налоговая база |
| 9.6 | taxRateIncomeValue | Decimal | Ставка |
| 9.7 | incomeTaxAmount | Decimal | Сумма налога |
| 9.8 | currentTradeFee | Decimal | Торговый сбор |
| 9.9 | deductedTradeFee | Decimal | Снижение на сбор |
| 9.10 | remainderTradeFee | Decimal | Остаток сбора |
| 9.11 | rsbStatus | Short | Статус расчета |
| 9.12 | month | Short | Месяц |
| 9.13 | year | Short | Год |

---

## 13. Сотрудники

### GET /api/v1/employee

**Входные параметры:**

| № | Название | Тип | Обязательность | Описание |
|---|----------|-----|----------------|----------|
| 1 | sort | string | нет | сотрудник / ИНН |
| 2 | search | string | нет | Поиск по ФИО/ИНН |
| 3 | page | Integer | да | Страница (1) |
| 4 | size | Integer | да | Размер (20) |

**Выходные параметры:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1 | result | array | Сотрудники |
| 2 | items | object | Сотрудник |
| 2.1 | Id | string{$uuid} | ID |
| 2.2 | Inn | string | ИНН |
| 2.3 | lastName | string | Фамилия |
| 2.4 | firstName | string | Имя |
| 2.5 | patronymic | string | Отчество |
| 2.6 | phone | string | Телефон |
| 2.7 | email | string | Email |

---

### GET /api/v1/employee/{id}

**Выходные параметры:**

| № | Поле | Тип | Описание |
|---|------|-----|----------|
| 1 | Id | string{$uuid} | ID |
| 2 | inn | string | ИНН |
| 3 | lastName | string | Фамилия |
| 4 | firstName | string | Имя |
| 5 | patronymic | string | Отчество |
| 6 | birthDate | string | Дата рождения |
| 7 | citizenshipId | string{$uuid} | Гражданство |
| 8 | gender | string{$enum} | Пол |
| 9 | documentTypeId | string{$uuid} | Тип документа |
| 10 | documentSeriesNumber | string | Серия/номер |
| 11 | snils | string | СНИЛС |
| 12 | specialStatus | boolean | Особый статус |
| 13 | phone | string | Телефон |
| 14 | email | string | Email |

---

### POST /api/v1/employee

**Запрос:**

| № | Название | Тип | Обязательность | Валидация |
|---|----------|-----|----------------|-----------|
| 1 | inn | String | да | 12 цифр |
| 2 | snils | String | да | XXX-XXX-XXX YY |
| 3 | lastName | String | да | Русские/латинские буквы |
| 4 | firstName | String | да | Русские/латинские буквы |
| 5 | patronymic | String | нет | - |
| 6 | birthDate | Date | да | После 1900-01-01 |
| 7 | citizenshipId | string{$uuid} | да | Из справочника |
| 8 | gender | string(enum) | да | MALE / FEMALE |
| 9 | documentTypeId | string{$uuid} | да | Из справочника |
| 10 | documentSeriesNumber | String | да | По шаблону |
| 11 | specialStatus | boolean | да | true / false |
| 12 | phone | string | нет | - |
| 13 | email | string | нет | - |

**Ответ (201):**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1.1 | Id | string{$uuid} | ID |
| 1.2-1.14 | ... | ... | Данные сотрудника |

---

### PUT /api/v1/employee/{id}

**Описание:** Редактирование сотрудника

**Входные/Выходные параметры:** Аналогично POST

---

### DELETE /api/v1/employee/{id}

**Ответ (204):** Сотрудник удален

---

## 15-16. НДФЛ

### GET /api/v1/pit-report

**Запрос:**

| № | Название | Тип | Обязательность | Описание |
|---|----------|-----|----------------|----------|
| 1 | dateFrom | string | нет | Дата от |
| 2 | dateTo | string | нет | Дата до |
| 3 | search | string | нет | Поиск |
| 4 | page | integer | нет | Страница (0) |
| 5 | pageSize | integer | нет | Размер (20) |

**Ответ:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1 | content | array | Отчеты НДФЛ |
| 1.1 | reportId | string (UUID) | ID отчета |
| 1.2 | name | string | Название |
| 1.3 | reportDate | date | Дата |
| 1.4 | status | string | Статус |
| 1.5 | deletable | boolean | Можно удалить |
| 1.6 | errorDetails | codeDescription | Ошибка |
| 1.7 | employeesCount | integer | Кол-во сотрудников |
| 1.8 | incomeSum | decimal | Сумма доходов |
| 1.9 | deductionSum | decimal | Сумма вычетов |
| 1.10 | taxBaseSum | decimal | Налоговая база |
| 1.11 | ndflSum | decimal | Сумма НДФЛ |
| 1.12 | withholdTaxAmount | decimal | Удержанный НДФЛ |
| 1.13 | fullReportLink | string (URL) | Ссылка |
| 1.14 | actualPaymentDate | date | Дата выплаты |
| 2 | currentPage | integer | Страница |
| 3 | pageSize | integer | Размер |
| 4 | totalPages | integer | Всего страниц |

**Статусы отчетов:**
- CREATED - Создан
- CALCULATING - Расчет НДФЛ
- CALCULATED - НДФЛ исчислен
- SENT - Отправлен в ФНС
- SUCCESS - Принят ФНС
- FAILED - Ошибка

---

### GET /api/v1/pit-report/{id}

**Ответ:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1 | report | object | Отчет |

**report:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1.1 | id | string (UUID) | ID |
| 1.2 | reportName | string | Название |
| 1.3 | status | string | Статус |
| 1.5 | deletable | boolean | Можно удалить |
| 1.6 | incomeSum | decimal | Доходы |
| 1.7 | deductionSum | decimal | Вычеты |
| 1.8 | taxBaseSum | decimal | Налоговая база |
| 1.9 | calculatedTaxAmount | decimal | НДФЛ |
| 1.10 | withholdTaxAmount | decimal | Удержанный |
| 1.11 | actualPaymentDate | date | Дата выплаты |
| 1.12 | reorganizationInfo | object | Реорганизация |
| 1.13 | errorDetails | codeDescription | Ошибка |
| 1.13 | employees | Employees[] | Сотрудники |

---

### POST /api/v1/pit-report

**Описание:** Создание отчета НДФЛ

**Ответ:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1 | reportId | UUID | ID отчета |
| 2 | name | string | Название |
| 5 | status | string | CREATED |
| 6-10 | ... | decimal | Суммы (0) |
| 11 | deletable | boolean | true |
| 12 | canAnnul | boolean | false |
| 14 | employees | array | [] |

---

### POST /api/v1/pit-report/{Id}/employee

**Описание:** Добавление сотрудника в отчет

**Запрос:**

| Поле | Тип | Обязательность | Описание |
|------|-----|----------------|----------|
| employeeId | UUID | да | ID сотрудника |
| employeeIncomeInfo | Array | да | Доходы сотрудника |

**employeeIncomeInfo:**

| № | Параметр | Тип | Обязательность | Описание |
|---|----------|-----|----------------|----------|
| 1 | paymentCalculationMonth | Short | да | Месяц (1-12) |
| 2 | paymentCalculationYear | Short | да | Год (>=2022) |
| 3 | paymentCode | String | да | Код выплаты |
| 4 | paymentAmount | BigDecimal | да | Сумма (>=0) |
| 5 | deductionsInfo | DeductionsInfo[] | нет | Вычеты |
| 6 | uninsuredPaymentInfo | UninsuredPaymentInfo[] | нет | Без взносов |
| 7 | avansPlatFix | Decimal | нет | Авансовые платежи |
| 8 | nomerUved | String | нет | Номер уведомления |
| 9 | dataUved | String | нет | Дата уведомления |
| 10 | noUved | String | нет | Код налогового органа |
| 11 | calculatedTaxAmount | BigDecimal | да | Исчисленный НДФЛ |
| 12 | withholdTaxAmount | BigDecimal | да | Удержанный НДФЛ |
| 13 | paidTaxAmount | BigDecimal | да | Перечисленный НДФЛ |

**Ответ:**

| № | Параметр | Тип | Описание |
|---|----------|-----|----------|
| 1 | message | string | "Отчет о доходах сотрудника добавлен" |
| 2 | report | object | Отчет |

---

### GET /api/v1/pit-report/{reportId}/employee/{employeeId}

**Описание:** Получение отчета по сотруднику

**Ответ:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1 | Id | UUID | ID |
| 2 | inn | string | ИНН |
| 4 | snils | string | СНИЛС |
| 5 | lastName | string | Фамилия |
| 6 | firstName | string | Имя |
| 7 | patronymic | string | Отчество |
| 8 | birthDate | date | Дата рождения |
| 9 | citizenshipId | string | Гражданство |
| 10 | gender | enum | Пол |
| 11 | documentTypeId | string | Тип документа |
| 12 | documentSeriesNumber | string | Серия/номер |
| 13 | specialStatus | boolean | Особый статус |
| 14 | employeeIncomeInfo | array | Доходы |

---

### PUT /api/v1/pit-report/{reportId}/employee/{employeeId}

**Описание:** Редактирование отчета по сотруднику

**Запрос:** Аналогично POST

**Ответ:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1 | message | string | "Данные сотрудника обновлены" |
| 2 | report | object | Актуальный отчет |

---

### DELETE /api/v1/pit-report/{id}

**Описание:** Удаление отчета НДФЛ

**Ответ:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1 | status | string | Статус |
| 2 | message | string | Сообщение |

---

### DELETE /api/v1/pit-report/{reportId}/employee/{employeeId}

**Описание:** Удаление сотрудника из отчета

**Ответ:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1 | message | string | "Сотрудник успешно удален" |
| 2 | report | object | Обновленный отчет |

---

### POST /api/v1/pit-report/{id}/calculate

**Описание:** Отправка отчета для расчета НДФЛ

**Запрос:**

| № | Название | Тип | Обязательность | Описание |
|---|----------|-----|----------------|----------|
| 1 | code | number | нет | Код реорганизации |
| 2 | inn | string | да (если code) | ИНН реорганизованной |
| 3 | kpp | string | да (если code) | КПП реорганизованной |

**Ответ:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1 | status | string | "CALCULATING" |
| 2 | message | string | "Запрос на расчет НДФЛ отправлен" |
| 3 | reportId | UUID | ID отчета |
| 4 | pollingRecommended | boolean | true |

---

### POST /api/v1/pit-report/{id}/send

**Описание:** Отправка отчета в ФНС

**Запрос:**

| Поле | Тип | Обязательность | Описание |
|------|-----|----------------|----------|
| paymentDate | Date | да | Дата фактического перечисления |
| reorganizationInfo | ReorganizationInfo | нет | Сведения о реорганизации |

**Примечание:** paymentDate передается только при первой отправке и не может изменяться при повторной передаче.

**Ответ:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1 | status | string | "SENT" |
| 2 | message | string | "Отчет по НДФЛ отправлен в ФНС" |

---

### POST /api/v1/pit-report/{id}/annul

**Описание:** Аннулирование отправленного отчета

**Ответ:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1 | status | string | "CREATED" |
| 2 | message | string | Сообщение |

---

## 17. Профиль налогоплательщика

### GET /api/v1/taxpayer

**Ответ:**

| № | Поле | Тип | Описание |
|---|------|-----|----------|
| 1.1 | name | string | Название организации / ИП |
| 1.2 | taxObject | string($enum) | INCOME / INCOME_MINUS_EXPENSES |
| 1.3 | inn | string | ИНН |
| 1.4 | kpp | string | КПП (только ЮЛ) |
| 1.6 | oktmo | string | ОКТМО |
| 1.8 | lastName | string | Фамилия контактного лица |
| 1.9 | firstName | string | Имя контактного лица |
| 1.10 | patronymic | string | Отчество |
| 1.11 | phone | string | Телефон |
| 1.12 | email | string | Email |
| 1.13 | registrationTime | string($date) | Дата постановки |
| 1.14 | unregistrationTime | string($date) | Дата снятия |
| 1.15 | unregistrationReason | string | Причина снятия |
| 1.16 | updateTime | string($date-time) | Дата обновления |
| 1.17 | contactPersonInfoUpdateTime | string($date-time) | Дата обновления контактов |
| 1.18 | permissions | array [] | Группы прав |
| 1.19 | successViolations | array [] | Нарушения |

---

### PUT /api/v1/taxpayer

**Запрос:**

| № | Название | Тип | Обязательность | Описание |
|---|----------|-----|----------------|----------|
| 1 | lastName | string | нет | Фамилия |
| 2 | firstName | string | нет | Имя |
| 3 | patronymic | string | нет | Отчество |
| 4 | phone | string | нет | Телефон |
| 5 | email | string | нет | Email |

**Неуспешный ответ:**

| Код | Описание |
|-----|----------|
| 400 | Ошибка валидации |
| 404 | Не найден |
| 500 | Внутренняя ошибка |

---

## 19. Снятие с учёта АУСН

### POST /api/v1/application/unregistration

**Запрос:**

| № | Поле | Тип | Описание | Обязательность |
|---|------|-----|----------|----------------|
| 1 | inn | String | ИНН НП | да |
| 2 | ulInformation | {UlInformation} | Информация о ЮЛ | нет |
| 3 | ipInformation | {IPInformation} | Информация о ИП | нет |
| 4 | reason | String | Код причины снятия | да |
| 5 | violationUnregistrationDate | Date | Дата нарушения | нет |
| 6 | violationCodes | String[] | Коды нарушений | нет |
| 7 | usnRegister | Integer | Переход на УСН (1/0) | да |
| 8 | usnRequisites | {UsnRequisites} | Реквизиты УСН | да (если usnRegister=1) |
| 9 | eshnRegister | Integer | Переход на ЕСХН (1/0) | да |
| 10 | eshnRequisites | {EshnRequisites} | Реквизиты ЕСХН | да (если eshnRegister=1) |

**reason:**
- OWN_FREE_WILL_NEW_TP - снятие по желанию с даты постановки (в течение 30 дней)
- OWN_FREE_WILL_NEXT_YEAR - снятие с 01.01 следующего года
- RESTRICTIONS_VIOLATION - снятие в связи с утратой права

**violationCodes:**
- ITEM_001 - Филиалы/обособленные подразделения
- ITEM_002 - Несоответствие территории
- ITEM_019 - Иные режимы налогообложения
- ITEM_021 - Договоры поручения/комиссии/агентские
- ITEM_023 - Доходы > 60 млн руб
- ITEM_028 - Средняя численность > 5 человек
- ITEM_029 - Счета в неуполномоченном банке
- OTHER_REASON - Иные причины

**UsnRequisites:**

| Поле | Тип | Описание |
|------|-----|----------|
| dateUsn | Integer | 1 - с января след. года, 2 - с начала месяца нарушения |
| taxObject | Integer | 1 - доходы, 2 - доходы минус расходы |

**EshnRequisites:**

| Поле | Тип | Описание |
|------|-----|----------|
| dateEshn | Integer | 1 - с января след. года, 2 - с начала месяца нарушения |

**Ответ:**

| Поле | Тип | Описание |
|------|-----|----------|
| uuid | String | ID заявки |

---

## 20. Смена объекта налогообложения

### POST /api/v1/application/change-tax-regime

**Запрос:**

| Поле | Тип | Описание | Обязательность |
|------|-----|----------|----------------|
| inn | string | ИНН НП | да |
| ipInformation | IpInformation | Информация о ИП | нет |
| ulInformation | UlInformation | Информация о ЮЛ | нет |
| updateRequestDate | string (DateTime) | Дата запроса | да |
| taxObject | string (enum) | INCOME / INCOME_MINUS_EXPENSES | да |
| dateUpdateType | string (enum) | IMMEDIATELY / NEXT_YEAR | да |

**Ответ:**

| Поле | Тип | Описание |
|------|-----|----------|
| uuid | String | ID заявки |

---

## 22. Изменение группы прав

### POST /api/v1/application/change_permission_request

**Запрос:**

| Поле | Тип | Описание | Обязательность |
|------|-----|----------|----------------|
| inn | String | ИНН НП | да |
| permission | String | Группа прав | да |

**permission:**
- DEFAULT - по умолчанию
- AGGREGATES - расширенная
- TAXES - максимальная

**Ответ:**

| Поле | Тип | Описание |
|------|-----|----------|
| uuid | String | ID заявки |

---

## 23. Отвязка от информационного партнера

### POST /api/v1/application/unbind-partner

**Заголовок:** Authorization: Bearer XXX

**Ответ (200):**

| Поле | Тип | Описание |
|------|-----|----------|
| message | string | Сообщение об отправке |

**Неуспешный ответ:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1 | error | string | ACTIVE_ACCOUNT / SERVER_UNAVAILABLE / INTERNAL_ERROR |
| 2 | message | string | Описание ошибки |
| 3 | timestamp | datetime | Время ошибки |

---

### GET /api/v1/application/unbind-partner/status

**Описание:** Проверка статуса отвязки

**Ответ:**

| № | Название | Тип | Описание |
|---|----------|-----|----------|
| 1 | status | enum | NOT_INIT / IN_PROGRESS / COMPLETED / ERROR |
| 2 | dateRequest | string/null | Дата отправки заявки |
| 3 | dateCompleted | string/null | Дата завершения |

**Поведение на фронте:**

| status | Что отображать | Кнопка «Отвязаться» |
|--------|----------------|---------------------|
| NOT_INIT | Показывать кнопку | да |
| IN_PROGRESS | "Отвязка в процессе с {dateRequest}" | нет |
| COMPLETED | "Вы отвязаны с {dateCompleted}" | нет |
| ERROR | Показать кнопку повторно | да |

---

## 25. Авторизация

### GET /api/v1/auth

**Заголовок:** Authorization: Bearer XXX (через GW) или X-Client-Data (напрямую)

**Ответ:**

| № | Поле | Тип | Описание |
|---|------|-----|----------|
| 1 | inn | String | ИНН НП |
| 2 | kpp | string | КПП |
| 3 | orgName | string | Название организации |
| 4 | representative | string | Представитель |
| 5 | phone | string | Телефон |
| 6 | email | string | Email |
| 7 | account | string | Счет |
| 8 | bic | string | БИК |
| 9 | correspondent | string | Корр. счет |
| 10 | roles | array(String) | Роли: AUSN_FULL, BANK_CLIENT, EX_BANK_CLIENT, GUEST |
| 11 | permissions | array(String) | Права банка |

---

### POST /api/v1/auth/by-code

**Content-Type:** application/json

**Запрос:**

| № | Поле | Тип | Описание | Обязательность |
|---|------|-----|----------|----------------|
| 1 | code | String | Код авторизации | + |
| 2 | redirectUri | String | URI для перенаправления | + |

**Ответ:**

| № | Поле | Тип | Описание |
|---|------|-----|----------|
| 1 | accessToken | String | Токен доступа |
| 2 | refreshToken | String | Токен обновления |

---

## Коды ошибок

| Код | Описание |
|-----|----------|
| SERVER_UNAVAILABLE | Сервер недоступен |
| INTERNAL_ERROR | Внутренняя ошибка сервера |
| ACTIVE_ACCOUNT | Активный счет |
| INVALID_INN | Неверный ИНН |
| VALIDATION_ERROR | Ошибка валидации |

---

## Справочники

### Коды признака налоговой базы (taxBaseCode)

| Код | Описание |
|-----|----------|
| 1 | Приход |
| 2 | Возврат прихода |
| 3 | Расход |
| 4 | Возврат расхода |
| 5 | Не налоговая база |

### Группы прав

| ID | Описание |
|----|----------|
| DEFAULT | По умолчанию |
| AGGREGATES | Просмотр агрегатов |
| TAXES | Реквизиты на уплату налога и ОСС |

### Статусы уведомлений

| Статус | Описание |
|--------|----------|
| INIT / IN_PROGRESS | В обработке |
| PROCESSING | В процессе |
| COMPLETED / SUCCESS | Успешно |
| ERROR / FAILED | Ошибка |
| CANCELLED | Отменено |

---

**Документация актуальна на дату выгрузки. Для получения последней версии обращайтесь к Atlassian Confluence.**
