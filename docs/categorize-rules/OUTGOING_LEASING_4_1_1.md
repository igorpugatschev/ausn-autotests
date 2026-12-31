# OUTGOING_LEASING_4_1_1

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 56 |
| **Priority** | 6 |
| **taxBaseCode** | 3 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.1.1 |

## Condition (SpEL)
```
cashFlowDirection.name == 'OUTGOING' and recipient != null and recipient.account != null and (recipient.account.startsWith('407') or recipient.account.startsWith('40802')) and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('оплат','платеж') and paymentPurpose.containsAnyIgnoreCase('лизинг','финансовой аренды')
```

## Test Cases

### Positive: TC-OUTGOING_LEASING_4_1_1-P-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="40702810000123456789", paymentPurpose="Лизинговый платеж"
**Expected:** ruleName="OUTGOING_LEASING_4_1_1", markupItems[0].taxBaseCode="3"

### Negative: TC-OUTGOING_LEASING_4_1_1-N-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="40802100900000000212", paymentPurpose="Оплата за товар"
**Expected:** rule not matched (no 'лизинг' in paymentPurpose)