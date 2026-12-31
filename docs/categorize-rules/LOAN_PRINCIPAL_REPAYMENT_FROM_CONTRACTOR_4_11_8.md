# LOAN_PRINCIPAL_REPAYMENT_FROM_CONTRACTOR_4_11_8

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 79 |
| **Priority** | 4 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.11.8 |

## Condition (SpEl)
```
cashFlowDirection.name == 'INCOMING' and payer != null and payer.account != null and (payer.account.startsWith('407') or payer.account.startsWith('408') or payer.account.startsWith('30232') or payer.account.startsWith('30233')) and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('займ', 'заем', 'заём', 'ссуд') and paymentPurpose.containsAnyIgnoreCase('возвр', 'расчет', 'расчёт', 'погашени', 'платеж по договору', 'платёж по договору') and !paymentPurpose.containsAnyIgnoreCase('предоставление', 'взнос', 'выдача', 'переплат', 'проценты', 'процентов', 'перечисление %', 'выплата %', 'оплата %', 'уплата %') and !(paymentPurpose.containsAnyIgnoreCase('процент') and paymentPurpose.containsAnyIgnoreCase('за пользование денежными средствами')) and !(paymentPurpose.containsAnyIgnoreCase('%') and paymentPurpose.containsAnyIgnoreCase('за пользование денежными средствами'))
```

## Test Cases

### Positive: TC-LOAN_PRINCIPAL_REPAYMENT_FROM_CONTRACTOR-P-001
**Input:** cashFlowDirection=INCOMING, payer.account="40702810000870003499", paymentPurpose="Возврат займа от контрагента"
**Expected:** ruleName="LOAN_PRINCIPAL_REPAYMENT_FROM_CONTRACTOR_4_11_8", markupItems[0].taxBaseCode="5"