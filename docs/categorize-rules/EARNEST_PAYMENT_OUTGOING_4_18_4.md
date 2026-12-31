# EARNEST_PAYMENT_OUTGOING_4_18_4

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 84 |
| **Priority** | 5 |
| **taxBaseCode** | 3 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.18.4 |

## Condition (SpEL)
```
cashFlowDirection.name == 'OUTGOING' and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('задаток','задатк')
```

## Test Cases

### Positive: TC-EARNEST_PAYMENT-P-001
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Внесение задатка по договору"
**Expected:** ruleName="EARNEST_PAYMENT_OUTGOING_4_18_4", markupItems[0].taxBaseCode="3"