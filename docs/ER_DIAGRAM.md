# ER-диаграмма базы данных AUSN

**Дата:** 2026-04-06  
**Источник:** GitLab (front-module + ausn-core, ветка develop)  
**Метод:** Статический анализ JPA @Entity классов

---

## 📊 Сводка

| Компонент | Entity классов | Таблиц | FK связей | Primary Key типов |
|-----------|---------------|--------|-----------|------------------|
| **front-module** | 38 | 38 | 30+ | UUID (37), Long IDENTITY (1) |
| **ausn-core** | 28 | 28 | 3 | INN String (12), UUID (8), Long IDENTITY (5), Composite (3) |
| **Итого** | **66** | **~60** (6 пересекаются) | **33+** | **2 типа архитектуры** |

### 🔍 Ключевое наблюдение

**Два разных подхода к хранению данных:**

| Характеристика | front-module | ausn-core |
|----------------|-------------|-----------|
| **Нормализация** | Полная (3NF) | Частичная (JSONB) |
| **Хранение** | Реляционные колонки | JSONB поля |
| **Связи** | 30+ ForeignKey | 3 ForeignKey |
| **Ключ** | UUID | ИНН (String) |
| **Операции** | Нормализованные | JSONB data поле |
| **Уведомления** | Нормализованные | JSONB data поле |

---

## 🏛️ ER-Diagram (PlantUML)

```plantuml
@startuml AUSN_ER_Diagram

!define PRIMARY_KEY(x) <b><color:red>x</color></b>
!define FOREIGN_KEY(x) <color:blue>x</color>
!define JSONB(x) <color:gray>x</color>

skinparam linetype ortho
skinparam entity {
    BackgroundColor White
    BorderColor SteelBlue
    ArrowColor SteelBlue
}

' ============================================
' CENTRAL ENTITY: TAXPAYER (front-module)
' ============================================
entity "taxpayers\n(TaxpayerEntity)" as taxpayers {
  * <color:red>id</color> : UUID <<PK>>
  --
  * <color:blue>inn</color> : VARCHAR(12) <<unique>>
  status : VARCHAR
  kpp : VARCHAR(4)
  name : VARCHAR
  lastName : VARCHAR
  firstName : VARCHAR
  patronymic : VARCHAR
  registrationTime : TIMESTAMP
  unregistrationTime : TIMESTAMP
  oktmo : VARCHAR
  taxObject : VARCHAR
  phone : VARCHAR
  email : VARCHAR
  unbindDate : DATE
  <color:gray>permissions</color> : JSONB
}

' ============================================
' APPLICATIONS DOMAIN
' ============================================
entity "applications\n(ApplicationEntity)" as applications {
  * <color:red>id</color> : UUID <<PK>>
  --
  * <color:blue>inn</color> : VARCHAR <<unique>>
  type : ENUM
  status : ENUM
  request : JSONB
  response : JSONB
  <color:blue>ul_info_id</color> : UUID <<FK>>
  <color:blue>ip_info_id</color> : UUID <<FK>>
  <color:blue>taxpayer_id</color> : UUID <<FK>>
}

entity "application_history\n(ApplicationHistoryEntity)" as app_history {
  * <color:red>id</color> : UUID <<PK>>
  --
  fnsAppId : VARCHAR
  type : ENUM
  direction : ENUM
  <color:gray>data</color> : JSONB
  <color:blue>application_id</color> : UUID <<FK>>
}

entity "applications_ul_information\n(UlInformationEntity)" as ul_info {
  * <color:red>id</color> : UUID <<PK>>
  --
  * <color:blue>inn</color> : VARCHAR <<unique>>
  organizationName : VARCHAR
  kpp : VARCHAR
}

entity "applications_ip_information\n(IpInformationEntity)" as ip_info {
  * <color:red>id</color> : UUID <<PK>>
  --
  * <color:blue>inn</color> : VARCHAR <<unique>>
  lastName : VARCHAR
  firstName : VARCHAR
  patronymic : VARCHAR
}

' ============================================
' EMPLOYEES DOMAIN
' ============================================
entity "employees\n(EmployeeEntity)" as employees {
  * <color:red>id</color> : UUID <<PK>>
  --
  lastName : VARCHAR
  firstName : VARCHAR
  patronymic : VARCHAR
  birthDate : DATE
  gender : ENUM
  snils : VARCHAR
  inn : VARCHAR
  specialStatus : VARCHAR
  documentSeriesNumber : VARCHAR
  deleted : BOOLEAN
  <color:blue>taxpayer_id</color> : UUID <<FK>>
  <color:blue>citizenship_id</color> : UUID <<FK>>
  <color:blue>document_type_id</color> : UUID <<FK>>
}

' ============================================
' OPERATIONS DOMAIN (front-module - нормализованный)
' ============================================
entity "operations\n(OperationEntity)" as operations {
  * <color:red>id</color> : UUID <<PK>>
  --
  * <color:blue>traceId</color> : VARCHAR <<unique>>
  operationId : VARCHAR
  docNo : VARCHAR
  amount : DECIMAL
  paymentPurpose : VARCHAR
  categorySource : ENUM
  drawDate : DATE
  chargeDate : DATE
  sortDate : FORMULA
  accountNumber : VARCHAR
  cashFlowDirection : ENUM
  operationType : ENUM
  currencyCode : VARCHAR
  exchangeRate : DECIMAL
  foreignCurrencyAmount : DECIMAL
  uin : VARCHAR
  kbk : VARCHAR
  oktmo : VARCHAR
  status : VARCHAR
  cancelStatus : VARCHAR
  <color:blue>taxpayer_id</color> : UUID <<FK>>
  <color:blue>payer_id</color> : UUID <<FK>>
  <color:blue>recipient_id</color> : UUID <<FK>>
}

entity "operation_side\n(OperationSideEntity)" as operation_side {
  * <color:red>id</color> : UUID <<PK>>
  --
  name : VARCHAR
  inn : VARCHAR
  corAccount : VARCHAR
  account : VARCHAR
  bic : VARCHAR
  kpp : VARCHAR
  bankName : VARCHAR
  isRecipient : BOOLEAN
}

entity "markup_items\n(MarkupItemEntity)" as markup_items {
  * <color:red>id</color> : UUID <<PK>>
  --
  type : ENUM
  <color:blue>operation_id</color> : UUID <<FK>>
}

entity "specific_item\n(SpecificItemEntity)" as specific_items {
  * <color:red>id</color> : UUID <<PK>>
  --
  taxBaseCode : VARCHAR
  categoryCode : VARCHAR
  taxBaseAmount : DECIMAL
  foreignCurrencyAmount : DECIMAL
  <color:blue>markup_item_id</color> : UUID <<FK>>
}

entity "categorized_buffer_operation\n(CategorizedOperationEntity)" as categorized_buffer {
  * <color:red>id</color> : UUID <<PK>>
  --
  traceId : VARCHAR
  operationId : VARCHAR
  status : VARCHAR
  statusMessage : VARCHAR
  categorySource : ENUM
  <color:gray>markupItems</color> : JSONB
  amount : DECIMAL
  drawDate : DATE
  chargeDate : DATE
}

entity "operations_to_reprocess\n(OperationToReprocessEntity)" as ops_reprocess {
  * <color:red>id</color> : UUID <<PK>>
  --
  reason : VARCHAR
  sentStatus : ENUM
  <color:blue>operation_id</color> : UUID <<FK>>
}

' ============================================
' PIT REPORTS DOMAIN
' ============================================
entity "pit_reports\n(PitReportEntity)" as pit_reports {
  * <color:red>id</color> : UUID <<PK>>
  --
  status : ENUM
  name : VARCHAR
  lastModifiedDate : DATE
  bankOperationId : VARCHAR
  paymentDate : DATE
  amount : DECIMAL
  calculatedTaxAmount : DECIMAL
  <color:blue>taxpayer_id</color> : UUID <<FK>>
}

entity "pit_report_employees\n(PitReportEmployeeEntity)" as pit_employees {
  * <color:red>id</color> : UUID <<PK>>
  --
  <color:blue>pit_report_id</color> : UUID <<FK>>
  <color:blue>employee_id</color> : UUID <<FK>>
}

entity "employee_income_info\n(EmployeeIncomeInfoEntity)" as emp_income {
  * <color:red>id</color> : UUID <<PK>>
  --
  paymentCalculationMonth : INT
  paymentCalculationYear : INT
  paymentCode : VARCHAR
  paymentAmount : DECIMAL
  calculatedTaxAmount : DECIMAL
  withholdTaxAmount : DECIMAL
  paidTaxAmount : DECIMAL
  <color:blue>pit_employee_id</color> : UUID <<FK>>
}

entity "deductions_info\n(DeductionsInfoEntity)" as deductions {
  * <color:red>id</color> : UUID <<PK>>
  --
  code : VARCHAR
  amount : DECIMAL
  <color:blue>income_info_id</color> : UUID <<FK>>
}

entity "uninsured_payment_info\n(UninsuredPaymentInfoEntity)" as uninsured {
  * <color:red>id</color> : UUID <<PK>>
  --
  code : VARCHAR
  amount : DECIMAL
  <color:blue>income_info_id</color> : UUID <<FK>>
}

entity "pit_report_annulments\n(PitReportAnnulmentEntity)" as pit_annulments {
  * <color:red>id</color> : UUID <<PK>>
  --
  status : ENUM
  <color:gray>refusalToAccept</color> : JSONB
  sentAt : TIMESTAMP
  resultReceivedAt : TIMESTAMP
  closedAt : TIMESTAMP
  <color:blue>pit_report_id</color> : UUID <<FK>>
}

entity "pit_reports_status_history\n(PitReportStatusHistoryEntity)" as pit_status_hist {
  * <color:red>id</color> : UUID <<PK>>
  --
  status : ENUM
  statusChangedDate : TIMESTAMP
  errorDetails : VARCHAR
  <color:gray>requisites</color> : JSONB
  <color:gray>refusalToAccept</color> : JSONB
  <color:blue>pit_report_id</color> : UUID <<FK>>
}

entity "reorganization_info\n(ReorganizationInfoEntity)" as reorg_info {
  * <color:red>id</color> : UUID <<PK>>
  --
  code : VARCHAR
  inn : VARCHAR
  kpp : VARCHAR
  <color:blue>pit_report_id</color> : UUID <<unique, FK>>
}

' ============================================
' ACCRUALS DOMAIN
' ============================================
entity "ens_balances\n(EnsBalanceEntity)" as ens_balances {
  * <color:red>id</color> : UUID <<PK>>
  --
  balance : DECIMAL
  dateChange : TIMESTAMP
  <color:blue>taxpayer_id</color> : UUID <<FK>>
}

entity "ens_requisites\n(EnsRequisiteEntity)" as ens_req {
  * <color:red>id</color> : UUID <<PK>>
  --
  field101 : VARCHAR
  field8 : VARCHAR
  field102 : VARCHAR
  field61 : VARCHAR
  field103..field109 : VARCHAR (15 полей)
  <color:blue>taxpayer_id</color> : UUID <<unique, FK>>
}

entity "oss_balances\n(OssBalanceEntity)" as oss_balances {
  * <color:red>id</color> : UUID <<PK>>
  --
  amount : DECIMAL
  date : DATE
  <color:blue>taxpayer_id</color> : UUID <<FK>>
}

entity "oss_requisites\n(OssRequisiteEntity)" as oss_req {
  * <color:red>id</color> : UUID <<PK>>
  --
  payerInn : VARCHAR
  payerKpp : VARCHAR
  payerName : VARCHAR
  recipientInn : VARCHAR
  recipientKpp : VARCHAR
  recipient : VARCHAR
  recipientAccount : VARCHAR
  recipientBankBik : VARCHAR
  ' ... 20+ полей
  <color:blue>taxpayer_id</color> : UUID <<unique, FK>>
}

entity "tax_charge_history\n(TaxChargeHistoryEntity)" as tax_charge_hist {
  * <color:red>id</color> : UUID <<PK>>
  --
  taxChargeId : VARCHAR
  groupTypeCode : ENUM
  amount : DECIMAL
  dueDate : DATE
  taxPeriodYear : INT
  taxPeriodMonth : INT
  paidSum : DECIMAL
  balanceSum : DECIMAL
  actionIsBuf : ENUM
  <color:gray>estimation</color> : JSONB
  <color:blue>taxpayer_id</color> : UUID <<FK>>
}

entity "balance_accounts\n(BalanceAccountEntity)" as balance_accts {
  * <color:red>id</color> : UUID <<PK>>
  --
  taxChargeId : VARCHAR
  taxPeriodMonth : INT
  taxPeriodYear : INT
  amount : DECIMAL
  effectiveTaxType : ENUM
  taxBaseAmount : DECIMAL
  taxRateValue : DECIMAL
  objectTaxAmount : DECIMAL
  <color:blue>taxpayer_id</color> : UUID <<FK>>
}

' ============================================
' KKT DOMAIN
' ============================================
entity "kkt_detalization_requests\n(KktDetalizationRequestEntity)" as kkt_requests {
  * <color:red>id</color> : UUID <<PK>>
  --
  * <color:blue>requestId</color> : VARCHAR <<unique>>
  name : VARCHAR
  operationTaxbaseCode : VARCHAR
  kktRegId : VARCHAR
  startDate : DATE
  endDate : DATE
  status : ENUM
  refusalToAccept : VARCHAR
  documentsCount : INT
  <color:blue>taxpayer_id</color> : UUID <<FK>>
}

entity "kkt_detalization_documents\n(KktDetalizationDocumentEntity)" as kkt_docs {
  * <color:red>id</color> : UUID <<PK>>
  --
  fiscalDocumentNumber : VARCHAR
  fiscalStorageDeviceNumber : VARCHAR
  kktRegId : VARCHAR
  dateTime : TIMESTAMP
  sum : DECIMAL
  taxBaseAmount : DECIMAL
  <color:blue>kkt_request_id</color> : UUID <<FK>>
}

' ============================================
' NOTIFICATIONS DOMAIN
' ============================================
entity "notifications\n(NotificationEntity)" as notifications {
  * <color:red>id</color> : UUID <<PK>>
  --
  * <color:blue>externalId</color> : VARCHAR <<unique>>
  sender : VARCHAR
  status : ENUM
  type : ENUM
  title : VARCHAR
  message : VARCHAR
  receivedAt : TIMESTAMP
  <color:blue>taxpayer_id</color> : UUID <<FK>>
}

entity "sms_queue\n(SmsQueueEntity)" as sms_queue {
  * <color:red>id</color> : UUID <<PK>>
  --
  notificationId : VARCHAR
  address : VARCHAR
  text : VARCHAR
  themeId : VARCHAR
  status : ENUM
  attemptCount : INT
  lastAttemptAt : TIMESTAMP
  errorDetails : VARCHAR
}

' ============================================
' DICTIONARIES (15 таблиц)
' ============================================
entity "citizenships\n(CitizenshipEntity)" as citizenships {
  * <color:red>id</color> : UUID <<PK>>
  --
  * <color:blue>code</color> : VARCHAR(3) <<unique>>
  alpha2 : VARCHAR(2)
  alpha3 : VARCHAR(3)
  nameShort : VARCHAR
  nameFull : VARCHAR
  active : BOOLEAN
}

entity "document_types\n(DocumentTypeEntity)" as doc_types {
  * <color:red>id</color> : UUID <<PK>>
  --
  * <color:blue>code</color> : VARCHAR <<unique>>
  * <color:blue>label</color> : VARCHAR <<unique>>
  documentNumberLabel : VARCHAR
  documentNumberPattern : VARCHAR
  documentNumberPlaceholder : VARCHAR
}

entity "payment_codes\n(PaymentCodeEntity)" as payment_codes {
  * <color:red>id</color> : UUID <<PK>>
  --
  code : VARCHAR
  label : VARCHAR
  active : BOOLEAN
}

entity "deduction_codes\n(DeductionCodeEntity)" as deduction_codes {
  * <color:red>id</color> : UUID <<PK>>
  --
  code : VARCHAR
  label : VARCHAR
  active : BOOLEAN
}

entity "payment_deduction_rules\n(PaymentDeductionRuleEntity)" as payment_deduction_rules {
  * <color:red>id</color> : UUID <<PK>>
  --
  active : BOOLEAN
  <color:blue>payment_code_id</color> : UUID <<FK>>
  <color:blue>deduction_code_id</color> : UUID <<FK>>
}

' ============================================
' OTHER ENTITIES
' ============================================
entity "income_sum_reports\n(IncomeSumReportEntity)" as income_reports {
  * <color:red>id</color> : UUID <<PK>>
  --
  year : INT
  month : INT
  totalIncomeBankSum : DECIMAL
  totalExpenseBankSum : DECIMAL
  totalIncomeKktSum : DECIMAL
  totalExpenseKktSum : DECIMAL
  <color:blue>taxpayer_id</color> : UUID <<FK>>
}

entity "frontend_feature_flags\n(FrontendFeatureFlagEntity)" as feature_flags {
  * <color:red>id</color> : Long <<PK, IDENTITY>>
  --
  inn : VARCHAR
  ffKey : VARCHAR
  ffValue : TEXT
}

entity "bank_info\n(BankInfoEntity)" as bank_info {
  * <color:red>id</color> : UUID <<PK>>
  --
  name : VARCHAR
  inn : VARCHAR
  address : VARCHAR
  phone : VARCHAR
  email : VARCHAR
}

entity "help_items\n(HelpItemEntity)" as help_items {
  * <color:red>id</color> : UUID <<PK>>
  --
  question : VARCHAR
  answer : VARCHAR
  sortOrder : INT
}

entity "production_calendar\n(ProductionCalendarEntity)" as prod_calendar {
  * <color:red>id</color> : UUID <<PK>>
  --
  date : DATE
  dateType : ENUM
  description : VARCHAR
}

' ============================================
' RELATIONSHIPS
' ============================================
taxpayers ||--o{ applications : "has"
taxpayers ||--o{ employees : "has"
taxpayers ||--o{ operations : "has"
taxpayers ||--o{ pit_reports : "has"
taxpayers ||--o{ ens_balances : "has"
taxpayers ||--o{ oss_balances : "has"
taxpayers ||--o{ tax_charge_hist : "has"
taxpayers ||--o{ balance_accts : "has"
taxpayers ||--o{ kkt_requests : "has"
taxpayers ||--o{ notifications : "has"
taxpayers ||--o{ income_reports : "has"
taxpayers ||--|| ens_req : "has"
taxpayers ||--|| oss_req : "has"

applications }o--|| ul_info : "references"
applications }o--|| ip_info : "references"
applications }o--|| taxpayers : "references"

app_history }o--|| applications : "belongs to"

employees }o--|| taxpayers : "belongs to"
employees }o--|| citizenships : "references"
employees }o--|| doc_types : "references"

operations }o--|| taxpayers : "belongs to"
operations }o--|| operation_side : "payer (FK)"
operations }o--|| operation_side : "recipient (FK)"

markup_items }o--|| operations : "belongs to"
specific_items }o--|| markup_items : "belongs to"
ops_reprocess }o--|| operations : "belongs to"

pit_reports }o--|| taxpayers : "belongs to"
pit_employees }o--|| pit_reports : "belongs to"
pit_employees }o--|| employees : "references"
emp_income }o--|| pit_employees : "belongs to"
deductions }o--|| emp_income : "belongs to"
uninsured }o--|| emp_income : "belongs to"
pit_annulments }o--|| pit_reports : "belongs to"
pit_status_hist }o--|| pit_reports : "belongs to"
reorg_info }o--|| pit_reports : "references"

kkt_docs }o--|| kkt_requests : "belongs to"

payment_deduction_rules }o--|| payment_codes : "references"
payment_deduction_rules }o--|| deduction_codes : "references"

@enduml
```

---

## 📊 ER-Diagram для ausn-core (JSONB-хранилище)

```plantuml
@startuml AUSN_Core_ER_Diagram

skinparam linetype ortho
skinparam entity {
    BackgroundColor LightYellow
    BorderColor DarkOrange
    ArrowColor DarkOrange
}

' ============================================
' PROFILES (центральный entity)
' ============================================
entity "profiles\n(Profile)" as profiles {
  * <color:red>inn</color> : VARCHAR <<PK, FK from BaseEntity>>
  --
  permission : ENUM
  registrationStatus : ENUM
  expectedRegistrationDate : DATE
  expectedUnregistrationDate : DATE
  <color:gray>ulInformation</color> : JSONB
  <color:gray>ipInformation</color> : JSONB
  bindPartnerStatus : ENUM
  bindPartnerDate : DATE
  createdDate : TIMESTAMP
  updatedDate : TIMESTAMP
}

' ============================================
' REGISTRATION PROCESSES
' ============================================
entity "registration_process\n(RegistrationProcess)" as reg_process {
  * <color:red>id</color> : Long <<PK, IDENTITY>>
  --
  inn : VARCHAR
  documentId : VARCHAR
  registrationExpectedDate : DATE
  expectedRegistrationDate : DATE
  registrationRequestDate : DATE
  taxObject : ENUM
  registrationId : VARCHAR
  registrationUuid : VARCHAR
  status : ENUM
  stage : ENUM
  <color:gray>refusalToAccept</color> : JSONB
  <color:gray>successViolations</color> : JSONB
  <color:gray>request</color> : JSONB
}

entity "possibility_taxpayer_process\n(PossibilityTaxpayerProcess)" as poss_process {
  * <color:red>id</color> : VARCHAR <<PK>>
  --
  inn : VARCHAR
  <color:gray>ulInformation</color> : JSONB
  <color:gray>ipInformation</color> : JSONB
  status : ENUM
  stage : ENUM
  expectedRegistrationDate : DATE
  <color:gray>possibleRegistrationNextMonthDateList</color> : JSONB
  <color:gray>violations</color> : JSONB
  <color:gray>refusalToAccept</color> : JSONB
}

entity "taxpayer_status\n(TaxpayerStatus)" as taxpayer_status {
  * <color:red>inn</color> : VARCHAR <<PK, FK>>
  --
  status : ENUM
  <color:gray>data</color> : JSONB
}

entity "taxpayer_registry\n(TaxpayerRegistry)" as taxpayer_registry {
  * <color:red>inn</color> : VARCHAR <<PK, FK>>
  --
  rawPeriods : VARCHAR
  <color:gray>periods</color> : JSONB
  status : ENUM
}

' ============================================
' OPERATIONS (JSONB)
' ============================================
entity "operations\n(Operation)" as operations_core {
  * <color:red>id</color> : VARCHAR <<PK>>
  --
  inn : VARCHAR
  <color:gray>data</color> : JSONB ' 30+ полей >>
  effectiveDate : DATE
  status : ENUM
  messageId : VARCHAR
  <color:gray>refusalToAccept</color> : JSONB
  <color:gray>errorReasons</color> : JSONB
  isToReprocess : BOOLEAN
}

entity "broken_operations\n(BrokenOperation)" as broken_ops {
  * <color:red>id</color> : UUID <<PK>>
  --
  operationId : VARCHAR
  inn : VARCHAR
  <color:gray>rawOperation</color> : JSONB
  status : ENUM
}

entity "operations_cancel\n(OperationCancel)" as ops_cancel {
  * <color:red>id</color> : Long <<PK, IDENTITY>>
  --
  inn : VARCHAR
  documentId : VARCHAR
  messageId : VARCHAR
  status : ENUM
  statusMessage : VARCHAR
  firstNotFoundDate : DATE
}

' ============================================
' NOTIFICATIONS (JSONB)
' ============================================
entity "notifications\n(Notification)" as notifications_core {
  * <color:red>id</color> : Long <<PK, IDENTITY>>
  --
  inn : VARCHAR
  messageId : VARCHAR
  <color:gray>data</color> : JSONB
  type : ENUM
  status : ENUM
  creationDateTime : TIMESTAMP
}

entity "notification_process\n(NotificationProcess)" as notif_process {
  * <color:red>inn</color> : VARCHAR <<PK, part of EmbeddedId>>
  * <color:red>id</color> : VARCHAR <<PK, part of EmbeddedId>>
  --
  status : ENUM
  type : ENUM
  messageId : VARCHAR
}

' ============================================
' PAYMENTS / PIT (JSONB)
' ============================================
entity "pit_report\n(PitReportEntity)" as pit_report_core {
  * <color:red>id</color> : VARCHAR <<PK>>
  --
  statusChangedDate : TIMESTAMP
  <color:gray>data</color> : JSONB
  status : ENUM
  <color:gray>refusalToAccept</color> : JSONB
}

entity "employees_info\n(EmployeesInfo)" as employees_info {
  * <color:red>id</color> : UUID <<PK>>
  --
  snils : VARCHAR
  innOrganization : VARCHAR
}

entity "dates_payment_info\n(DatesPaymentInfo)" as dates_payment {
  * <color:red>id</color> : UUID <<PK>>
  --
  lastModifiedDate : DATE
  yearPayment : INT
  monthPayment : INT
  <color:blue>employees_info_id</color> : UUID <<FK>>
}

entity "payments_info\n(PaymentsInfo)" as payments_info {
  * <color:red>id</color> : UUID <<PK>>
  --
  amountPayment : DECIMAL
  codePayment : VARCHAR
  <color:blue>dates_payment_id</color> : UUID <<FK>>
}

entity "ens_balance\n(EnsBalance)" as ens_balance_core {
  * <color:red>inn</color> : VARCHAR <<PK, FK>>
  --
  <color:gray>lkEns</color> : JSONB ' saldoEns, dateChange >>
}

entity "ens_requisites\n(EnsRequisite)" as ens_req_core {
  * <color:red>inn</color> : VARCHAR <<PK, FK>>
  --
  <color:gray>data</color> : JSONB ' 16 field полей >>
  status : ENUM
}

' ============================================
' CANCELLATION
' ============================================
entity "cancel_document\n(CancelDocumentEntity)" as cancel_doc {
  * <color:red>id</color> : VARCHAR <<PK>>
  --
  inn : VARCHAR
  cancelRequestDate : TIMESTAMP
  documentId : VARCHAR
  type : ENUM
  status : ENUM
  <color:gray>refusalToAccept</color> : JSONB
}

' ============================================
# OTHER PROCESSES
' ============================================
entity "change_tax_regime_process\n(ChangeTaxRegimeProcess)" as tax_regime_proc {
  * <color:red>id</color> : Long <<PK, IDENTITY>>
  --
  inn : VARCHAR
  outerId : VARCHAR
  status : ENUM
  requestId : VARCHAR
  <color:gray>refusalToAccept</color> : JSONB
}

entity "unbind_partner_process\n(UnbindPartnerProcess)" as unbind_proc {
  * <color:red>id</color> : Long <<PK, IDENTITY>>
  --
  inn : VARCHAR
  outerId : VARCHAR
  status : ENUM
  requestId : VARCHAR
  <color:gray>refusalToAccept</color> : JSONB
  unbindDate : DATE
}

entity "unregistration_process\n(UnregistrationProcess)" as unreg_proc {
  * <color:red>documentId</color> : VARCHAR <<PK>>
  --
  inn : VARCHAR
  unregistrationId : VARCHAR
  <color:gray>data</color> : JSONB
  status : ENUM
  stage : ENUM
  <color:gray>refusalToAccept</color> : JSONB
}

entity "fd_report_process\n(FDReportProcess)" as fd_proc {
  * <color:red>id</color> : Long <<PK, IDENTITY>>
  --
  outerId : VARCHAR
  inn : VARCHAR
  requestId : VARCHAR
  status : ENUM
  <color:gray>refusalToAccept</color> : JSONB
}

entity "balance_accounts_v2\n(BalanceAccountV2)" as balance_v2 {
  * <color:red>inn</color> : VARCHAR <<PK, FK>>
  --
  <color:gray>data</color> : JSONB ' AusnTaxReport с Estimations >>
  status : ENUM
}

entity "tax_charge_history\n(TaxChargeHistory)" as tax_charge_core {
  * <color:red>id</color> : UUID <<PK>>
  --
  inn : VARCHAR
  status : ENUM
  <color:gray>data</color> : JSONB ' AusnTaxReport с Estimations >>
  sentAt : TIMESTAMP
}

entity "permissions_process\n(PermissionsProcess)" as perm_proc {
  * <color:red>id</color> : Long <<PK, IDENTITY>>
  --
  inn : VARCHAR
  outerId : VARCHAR
  grantedPermissionId : VARCHAR
  permission : ENUM
  status : ENUM
  stage : ENUM
  processingTime : TIMESTAMP
  <color:gray>refusalToAccept</color> : JSONB
}

entity "message_requests\n(MessageRequest)" as msg_req {
  * <color:red>id</color> : VARCHAR <<PK>>
  --
  status : ENUM
  type : ENUM ' 50+ типов >>
  <color:gray>params</color> : JSONB
}

entity "dbo_chunks\n(DboChunkEntity)" as dbo_chunks {
  * <color:red>messageId</color> : VARCHAR <<PK, part of Composite>>
  * <color:red>chunkIndex</color> : INT <<PK, part of Composite>>
  --
  action : VARCHAR
  <color:gray>innList</color> : JSONB
  state : ENUM
}

' ============================================
# RELATIONSHIPS (только 3 FK в ausn-core!)
' ============================================
employees_info ||--o{ dates_payment : "has"
dates_payment ||--o{ payments_info : "has"

@enduml
```

---

## 🔗 Пересекающиеся таблицы между репозиториями

| Таблица | front-module | ausn-core | Конфликт? |
|---------|-------------|-----------|-----------|
| `operations` | Нормализованная (30+ колонок) | JSONB (`data` поле) | ⚠️ Разные структуры |
| `notifications` | Нормализованная (7 колонок) | JSONB (`data` поле) | ⚠️ Разные структуры |
| `ens_requisites` | Нормализованная (15 полей) | JSONB (`data` поле) | ⚠️ Разные структуры |
| `tax_charge_history` | Нормализованная (10+ полей) | JSONB (`data` поле) | ⚠️ Разные структуры |
| `pit_reports` / `pit_report` | Нормализованная | JSONB | ⚠️ Разные имена и структуры |
| `ens_balances` / `ens_balance` | Нормализованная | JSONB (`lkEns`) | ⚠️ Разные имена и структуры |

**Вывод:** Вероятно, это **разные базы данных** — front-module и ausn-core работают с отдельными PostgreSQL схемами/инстансами.

---

## 📊 Сводная таблица всех сущностей

### front-module (38 таблиц)

| Домен | Таблиц | Ключевые сущности |
|-------|--------|------------------|
| **Налогоплательщики** | 1 | taxpayers |
| **Заявки** | 4 | applications, application_history, ul_information, ip_information |
| **Сотрудники** | 1 | employees |
| **Операции** | 6 | operations, operation_side, markup_items, specific_items, categorized_buffer, ops_reprocess |
| **PIT отчёты** | 8 | pit_reports, pit_employees, emp_income, deductions, uninsured, annulments, status_hist, reorg_info |
| **Начисления** | 5 | ens_balances, oss_balances, ens_req, oss_req, tax_charge_hist, balance_accts |
| **ККТ** | 2 | kkt_requests, kkt_docs |
| **Уведомления** | 2 | notifications, sms_queue |
| **Справочники** | 15 | citizenships, doc_types, payment_codes, deduction_codes, +11 |
| **Прочее** | 4 | income_reports, feature_flags, bank_info, help_items, prod_calendar |

### ausn-core (28 таблиц)

| Домен | Таблиц | Ключевые сущности |
|-------|--------|------------------|
| **Профили** | 1 | profiles |
| **Регистрация** | 3 | registration_process, possibility_process, taxpayer_status |
| **Операции** | 3 | operations, broken_operations, ops_cancel |
| **Уведомления** | 2 | notifications, notif_process |
| **Платежи** | 5 | pit_report, employees_info, dates_payment, payments_info, ens_balance, ens_req |
| **Процессы** | 6 | cancel_doc, tax_regime_proc, unbind_proc, unreg_proc, fd_proc, perm_proc |
| **Балансы** | 2 | balance_v2, tax_charge_hist |
| **Запросы** | 1 | message_requests |
| **DBO чанки** | 4 | dbo_chunks, chunk_errors, chunked_out, chunked_payload |
| **Реестр** | 1 | taxpayer_registry |

---

**Следующий шаг:** Этап 1.4 — Анализ внешних интеграций (DBO, ФНС, Kafka)
