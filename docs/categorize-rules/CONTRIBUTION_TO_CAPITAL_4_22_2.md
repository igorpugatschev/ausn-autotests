# CONTRIBUTION_TO_CAPITAL_4_22_2

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 112 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.22.2 |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING' and payer != null and payer.account != null and (payer.account.startsWith('40817') or payer.account.startsWith('40820') or payer.account.startsWith('30232') or payer.account.startsWith('20202')) and paymentPurpose != null and (paymentPurpose.containsAllIgnoreCase('вклад', 'уставный капитал') or paymentPurpose.containsAllIgnoreCase('взнос', 'уставный капитал') or paymentPurpose.containsAllIgnoreCase('вклад', 'уставной капитал') or paymentPurpose.containsAllIgnoreCase('взнос', 'уставной капитал') or paymentPurpose.containsAllIgnoreCase('вклад', 'складочный капитал') or paymentPurpose.containsAllIgnoreCase('взнос', 'складочный капитал') or paymentPurpose.containsAllIgnoreCase('вклад', 'добавочный капитал') or paymentPurpose.containsAllIgnoreCase('взнос', 'добавочный капитал') or paymentPurpose.containsAllIgnoreCase('вклад', 'в имущество')) and !paymentPurpose.toLowerCase().contains('возврат') and !paymentPurpose.toLowerCase().contains('комисси')
```

## Test Cases

### Positive: TC-CONTRIBUTION_TO_CAPITAL_4_22_2-P-001
**Input:** cashFlowDirection=INCOMING, payer.account="40817810800000001234", paymentPurpose="Вклад в уставный капитал"
**Expected:** ruleName="CONTRIBUTION_TO_CAPITAL_4_22_2", markupItems[0].taxBaseCode="5"

### Positive: TC-CONTRIBUTION_TO_CAPITAL_4_22_2-P-002
**Input:** cashFlowDirection=INCOMING, payer.account="30232810000000001234", paymentPurpose="Взнос в добавочный капитал"
**Expected:** ruleName="CONTRIBUTION_TO_CAPITAL_4_22_2", markupItems[0].taxBaseCode="5"

### Negative: TC-CONTRIBUTION_TO_CAPITAL_4_22_2-N-001
**Input:** cashFlowDirection=INCOMING, payer.account="40817810800000001234", paymentPurpose="Возврат вклада в уставный капитал"
**Expected:** rule not matched (contains 'возврат')