# INCOMING_FROM_FOREIGN_CONTRACTOR_4_1_4

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 37 |
| **Priority** | 7 |
| **taxBaseCode** | 1 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.1.4 |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING' and payer != null and payer.account != null and (payer.account.matches('^[A-Z].*') or payer.account.startsWith('30111')) and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('референс','reference','swift')
```

## Test Cases

### Positive: TC-INCOMING_FROM_FOREIGN_CONTRACTOR_4_1_4-P-001
**Input:** cashFlowDirection=INCOMING, payer.account="DE89370400440532013000", paymentPurpose="Payment reference invoice 123"
**Expected:** ruleName="INCOMING_FROM_FOREIGN_CONTRACTOR_4_1_4", markupItems[0].taxBaseCode="1"

### Positive: TC-INCOMING_FROM_FOREIGN_CONTRACTOR_4_1_4-P-002
**Input:** cashFlowDirection=INCOMING, payer.account="30111810400000001234", paymentPurpose="SWIFT transfer reference"
**Expected:** ruleName="INCOMING_FROM_FOREIGN_CONTRACTOR_4_1_4", markupItems[0].taxBaseCode="1"

### Negative: TC-INCOMING_FROM_FOREIGN_CONTRACTOR_4_1_4-N-001
**Input:** cashFlowDirection=INCOMING, payer.account="DE89370400440532013000", paymentPurpose="Payment without reference"
**Expected:** rule not matched (no reference marker)