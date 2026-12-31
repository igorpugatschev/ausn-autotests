# EXCESS_PAYMENT_REFUND_4_14_3_4

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 17 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.14.3.4 |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING' and paymentPurpose != null and payer != null and payer.account != null and payer.account.startsWith('03') and paymentPurpose.containsAllIgnoreCase('возврат средств', 'по делу об административном правонарушении')
```

## Test Cases

### Positive: TC-EXCESS_REFUND_4-P-001
**Input:** cashFlowDirection=INCOMING, payer.account="03900000000000045678", paymentPurpose="Возврат средств по делу об административном правонарушении"
**Expected:** ruleName="EXCESS_PAYMENT_REFUND_4_14_3_4", markupItems[0].taxBaseCode="5"