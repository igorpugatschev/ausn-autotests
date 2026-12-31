# SPECIAL_MARKUP_BASE_PLUS_B_OUTGOING

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 93 |
| **Priority** | 1 |
| **taxBaseCode** | 3 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | Спец-кодировка |

## Condition (SpEL)
```
cashFlowDirection.name == 'OUTGOING' and paymentPurpose != null and paymentPurpose.toLowerCase().contains('+б+')
```

## Test Cases

### Positive: TC-SPECIAL_MARKUP_BASE_PLUS_B_OUTGOING-P-001
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Списание +Б+ расход"
**Expected:** ruleName="SPECIAL_MARKUP_BASE_PLUS_B_OUTGOING", markupItems[0].taxBaseCode="3"

### Negative: TC-SPECIAL_MARKUP_BASE_PLUS_B_OUTGOING-N-001
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Поступление +Б+ приход"
**Expected:** ruleName != "SPECIAL_MARKUP_BASE_PLUS_B_OUTGOING"