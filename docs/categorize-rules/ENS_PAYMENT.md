# ENS_PAYMENT

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 28 |
| **Priority** | 2 |
| **taxBaseCode** | 5 |
| **categoryCode** | 9 |
| **enabled** | true |
| **FNS Section** | ЕНС |

## Condition (SpEL)
```
kbk == '18201061201010000510'
```

## Test Cases

### Positive: TC-ENS_PAYMENT-P-001
**Input:** kbk="18201061201010000510", cashFlowDirection=OUTGOING, paymentPurpose="ЕНС платеж"
**Expected:** ruleName="ENS_PAYMENT", markupItems[0].taxBaseCode="5", markupItems[0].categoryCode="9"

### Negative: TC-ENS_PAYMENT-N-001
**Input:** kbk="18201060102010000610", paymentPurpose="Другой платеж"
**Expected:** ruleName != "ENS_PAYMENT"