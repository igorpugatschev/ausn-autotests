# LOAN_ISSUANCE_TO_CONTRACTOR_4_11_7

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 78 |
| **Priority** | 6 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.11.7 |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and recipient != null and recipient.account != null and (recipient.account.startsWith('407') or recipient.account.startsWith('408') or recipient.account.startsWith('30233') or recipient.account.startsWith('30302')) and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('займ', 'заем', 'заём', 'ссуд')
```

## Test Cases

### Positive: TC-LOAN_ISSUANCE_TO_CONTRACTOR-P-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="40702810000870003499", paymentPurpose="Выдача займа контрагенту"
**Expected:** ruleName="LOAN_ISSUANCE_TO_CONTRACTOR_4_11_7", markupItems[0].taxBaseCode="5"