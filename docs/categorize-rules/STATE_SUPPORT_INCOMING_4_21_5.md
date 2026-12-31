# STATE_SUPPORT_INCOMING_4_21_5

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 89 |
| **Priority** | 5 |
| **taxBaseCode** | 1 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.21.5 |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING' and payer != null and payer.account != null and paymentPurpose != null and (((payer.account.startsWith('03') and paymentPurpose.containsAnyIgnoreCase('предоставлен','пред.','перечислен','выплат') and paymentPurpose.containsAnyIgnoreCase('грант','субсиди')) or (payer.account.startsWith('47422') and paymentPurpose.containsAnyIgnoreCase('субсиди')))) and !(paymentPurpose.containsAllIgnoreCase('по постановлению Правительства РФ','1513') or paymentPurpose.containsAllIgnoreCase('по постановлению Правительства РФ','№ 1513') or paymentPurpose.containsAnyIgnoreCase('корон','целевое фин','целевого фин'))
```

## Test Cases

### Positive: TC-STATE_SUPPORT_INCOMING_4_21_5-P-001
**Input:** cashFlowDirection=INCOMING, payer.account="03212610000000001845", paymentPurpose="Субсидия предоставлена на развитие"
**Expected:** ruleName="STATE_SUPPORT_INCOMING_4_21_5", markupItems[0].taxBaseCode="1"

### Positive: TC-STATE_SUPPORT_INCOMING_4_21_5-P-002
**Input:** cashFlowDirection=INCOMING, payer.account="47422810000000001234", paymentPurpose="Субсиди перечислена"
**Expected:** ruleName="STATE_SUPPORT_INCOMING_4_21_5", markupItems[0].taxBaseCode="1"

### Negative: TC-STATE_SUPPORT_INCOMING_4_21_5-N-001
**Input:** cashFlowDirection=INCOMING, payer.account="03212610000000001845", paymentPurpose="Субсидия по постановлению Правительства РФ № 1513"
**Expected:** rule not matched (ПП РФ 1513 exclusion)