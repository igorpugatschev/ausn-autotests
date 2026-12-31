# SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 90 |
| **Priority** | 1 |
| **taxBaseCode** | 4 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | Спец-кодировка |

## Condition (SpEL)
```
paymentPurpose != null and paymentPurpose.toLowerCase().contains('+р+')
```

## Test Cases

### Positive: TC-SPECIAL_MARKUP_EXPENSE_REFUND-P-001
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Оплата +Р+ возврат расхода"
**Expected:** ruleName="SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R", markupItems[0].taxBaseCode="4"

### Negative: TC-SPECIAL_MARKUP_EXPENSE_REFUND-N-001
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Оплата +Р+ возврат"
**Expected:** ruleName != "SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R"