# SPECIAL_MARKUP_BASE_PLUS_B_INCOMING

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 92 |
| **Priority** | 1 |
| **taxBaseCode** | 1 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | Спец-кодировка |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING' and paymentPurpose != null and paymentPurpose.toLowerCase().contains('+б+')
```

## Test Cases

### Positive: TC-SPECIAL_MARKUP_BASE_PLUS_B_INCOMING-P-001
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Поступление +Б+ приход"
**Expected:** ruleName="SPECIAL_MARKUP_BASE_PLUS_B_INCOMING", markupItems[0].taxBaseCode="1"

### Negative: TC-SPECIAL_MARKUP_BASE_PLUS_B_INCOMING-N-001
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Списание +Б+ расход"
**Expected:** ruleName != "SPECIAL_MARKUP_BASE_PLUS_B_INCOMING"