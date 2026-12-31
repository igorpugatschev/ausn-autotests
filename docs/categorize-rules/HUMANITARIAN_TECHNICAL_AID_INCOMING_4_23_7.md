# HUMANITARIAN_TECHNICAL_AID_INCOMING_4_23_7

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 115 |
| **Priority** | 4 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.23.7 |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING' and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('гуманитарная помощь','гуманитарной помощи','техническая помощь','технической помощи')
```

## Test Cases

### Positive: TC-HUMANITARIAN_TECHNICAL_AID_INCOMING_4_23_7-P-001
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Гуманитарная помощь"
**Expected:** ruleName="HUMANITARIAN_TECHNICAL_AID_INCOMING_4_23_7", markupItems[0].taxBaseCode="5"

### Positive: TC-HUMANITARIAN_TECHNICAL_AID_INCOMING_4_23_7-P-002
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Техническая помощь получена"
**Expected:** ruleName="HUMANITARIAN_TECHNICAL_AID_INCOMING_4_23_7", markupItems[0].taxBaseCode="5"

### Negative: TC-HUMANITARIAN_TECHNICAL_AID_INCOMING_4_23_7-N-001
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Гуманитарная помощь отправлена"
**Expected:** rule not matched (OUTGOING direction)