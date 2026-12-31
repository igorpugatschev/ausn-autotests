# SPECIAL_MARKUP_INCOME_REFUND_PLUS_P

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 95 |
| **Priority** | 1 |
| **taxBaseCode** | 2 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | Спец-кодировка |

## Condition (SpEL)
```
paymentPurpose != null and paymentPurpose.toLowerCase().contains('+п+')
```

## Test Cases

### Positive: TC-SPECIAL_MARKUP_INCOME_REFUND_PLUS_P-P-001
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Возврат +П+ приход"
**Expected:** ruleName="SPECIAL_MARKUP_INCOME_REFUND_PLUS_P", markupItems[0].taxBaseCode="2"

### Negative: TC-SPECIAL_MARKUP_INCOME_REFUND_PLUS_P-N-001
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Оплата +П+ без возврата"
**Expected:** ruleName != "SPECIAL_MARKUP_INCOME_REFUND_PLUS_P"