# SPECIAL_MARKUP_NON_TAXABLE_PLUS_N

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 94 |
| **Priority** | 1 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | Спец-кодировка |

## Condition (SpEL)
```
paymentPurpose != null and paymentPurpose.toLowerCase().contains('+н+')
```

## Test Cases

### Positive: TC-SPECIAL_MARKUP_NON_TAXABLE_PLUS_N-P-001
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Операция +Н+ не taxable"
**Expected:** ruleName="SPECIAL_MARKUP_NON_TAXABLE_PLUS_N", markupItems[0].taxBaseCode="5"

### Negative: TC-SPECIAL_MARKUP_NON_TAXABLE_PLUS_N-N-001
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Поступление без маркера"
**Expected:** ruleName != "SPECIAL_MARKUP_NON_TAXABLE_PLUS_N"