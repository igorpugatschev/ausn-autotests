# SPECIAL_MARKUP_EXPENSES_REFUND

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 230 |
| **Priority** | 1 |
| **enabled** | true |

## Condition (SpEl)
```
cashFlowDirection.name == 'INCOMING' and paymentPurpose != null and paymentPurpose.toLowerCase().contains('+в+')
```

## Test Cases

### Positive: TC-SPECIAL_MARKUP_EXPENSES_REFUND-P-001
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Возврат +в+ расходов"
**Expected:** ruleName="SPECIAL_MARKUP_EXPENSES_REFUND"

### Negative: TC-SPECIAL_MARKUP_EXPENSES_REFUND-N-001
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Просто возврат"
**Expected:** rule not matched (no '+в+' in paymentPurpose)
