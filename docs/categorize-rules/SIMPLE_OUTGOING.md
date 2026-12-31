# SIMPLE_OUTGOING

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 2 |
| **Priority** | 10 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | Fallback |

## Condition (SpEL)
```
cashFlowDirection.name == 'OUTGOING'
```

## Test Cases

### Positive: TC-SIMPLE_OUTGOING-P-001
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Оплата поставщику"
**Expected:** ruleName="SIMPLE_OUTGOING", markupItems[0].taxBaseCode="5"

### Negative: TC-SIMPLE_OUTGOING-N-001
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Поступление от покупателя"
**Expected:** rule not matched (INCOMING direction)