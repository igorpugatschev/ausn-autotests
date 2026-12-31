# GRATUITOUS_RECEIPT_INCOMING_4_20_2

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 88 |
| **Priority** | 6 |
| **taxBaseCode** | 1 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.20.2 |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING' and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('безвозмездн','дарени','финансовая помощь','финансовой помощи','бескорыстн')
```

## Test Cases

### Positive: TC-GRATUITOUS_RECEIPT_INCOMING_4_20_2-P-001
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Безвозмездное поступление средств"
**Expected:** ruleName="GRATUITOUS_RECEIPT_INCOMING_4_20_2", markupItems[0].taxBaseCode="1"

### Positive: TC-GRATUITOUS_RECEIPT_INCOMING_4_20_2-P-002
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Дарение от контрагента"
**Expected:** ruleName="GRATUITOUS_RECEIPT_INCOMING_4_20_2", markupItems[0].taxBaseCode="1"

### Positive: TC-GRATUITOUS_RECEIPT_INCOMING_4_20_2-P-003
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Финансовая помощь от учредителя"
**Expected:** ruleName="GRATUITOUS_RECEIPT_INCOMING_4_20_2", markupItems[0].taxBaseCode="1"

### Negative: TC-GRATUITOUS_RECEIPT_INCOMING_4_20_2-N-001
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Безвозмездная передача"
**Expected:** rule not matched (OUTGOING direction)