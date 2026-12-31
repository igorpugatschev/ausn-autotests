# SPECIAL_MARKUP_PAYMENT_REFUND

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 237 |
| **Priority** | 1 |
| **enabled** | true |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and paymentPurpose != null and paymentPurpose.toLowerCase().contains('+в+')
```

## Test Cases

### Positive: TC-SPECIAL_MARKUP_PAYMENT_REFUND-P-001
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Выплата +в+ возврат"
**Expected:** ruleName="SPECIAL_MARKUP_PAYMENT_REFUND"

### Negative: TC-SPECIAL_MARKUP_PAYMENT_REFUND-N-001
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Простая выплата"
**Expected:** rule not matched (no '+в+' in paymentPurpose)
