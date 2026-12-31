# LOAN_REPAYMENT_4_11_3

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 108 |
| **Priority** | 4 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.11.3 |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and recipient != null and recipient.account != null and (recipient.account.startsWith('452') or recipient.account.startsWith('454') or recipient.account.startsWith('458')) and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('кредит','овердрафт') and !paymentPurpose.containsAnyIgnoreCase('процент','%')
```

## Test Cases

### Positive: TC-LOAN_REPAYMENT-P-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="45202810000870003499", paymentPurpose="Погашение кредита"
**Expected:** ruleName="LOAN_REPAYMENT_4_11_3", markupItems[0].taxBaseCode="5"