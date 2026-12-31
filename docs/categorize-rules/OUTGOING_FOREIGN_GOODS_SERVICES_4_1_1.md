# OUTGOING_FOREIGN_GOODS_SERVICES_4_1_1

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 59 |
| **Priority** | 6 |
| **taxBaseCode** | 3 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.1.1 |

## Condition (SpEL)
```
cashFlowDirection.name == 'OUTGOING' and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('invoice','payment','contract','contr') and (currencyCode != 'RUB' or (recipient != null and recipient.account != null and recipient.account.matches('^[A-Z].*'))) and !paymentPurpose.containsAnyIgnoreCase('deposit guarantee','security deposit','penalty','fine')
```

## Test Cases

### Positive: TC-OUTGOING_FOREIGN_GOODS_SERVICES_4_1_1-P-001
**Input:** cashFlowDirection=OUTGOING, currencyCode="USD", paymentPurpose="Invoice payment for services"
**Expected:** ruleName="OUTGOING_FOREIGN_GOODS_SERVICES_4_1_1", markupItems[0].taxBaseCode="3"

### Positive: TC-OUTGOING_FOREIGN_GOODS_SERVICES_4_1_1-P-002
**Input:** cashFlowDirection=OUTGOING, recipient.account="DE89370400440532013000", paymentPurpose="Contract payment"
**Expected:** ruleName="OUTGOING_FOREIGN_GOODS_SERVICES_4_1_1", markupItems[0].taxBaseCode="3"

### Negative: TC-OUTGOING_FOREIGN_GOODS_SERVICES_4_1_1-N-001
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Security deposit for contract"
**Expected:** rule not matched (security deposit exclusion)