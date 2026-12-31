# LOAN_PRINCIPAL_REPAYMENT_TO_CONTRACTOR_4_11_6

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 77 |
| **Priority** | 6 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.11.6 |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and recipient != null and recipient.account != null and (recipient.account.startsWith('407') or recipient.account.startsWith('408') or recipient.account.startsWith('30233') or recipient.account.startsWith('30302')) and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('займ', 'заем', 'заём', 'ссуд') and paymentPurpose.containsAnyIgnoreCase('возврат', 'расчет', 'расчёт', 'погашени', 'платеж по договору', 'платёж по договору')
```

## Test Cases

### Positive: TC-LOAN_PRINCIPAL_REPAYMENT_TO_CONTRACTOR-P-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="40702810000870003499", paymentPurpose="Возврат займа контрагенту"
**Expected:** ruleName="LOAN_PRINCIPAL_REPAYMENT_TO_CONTRACTOR_4_11_6", markupItems[0].taxBaseCode="5"