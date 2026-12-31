# TARGETED_FINANCING_INCOMING_4_21_1

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 111 |
| **Priority** | 7 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.21.1 |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING' and paymentPurpose != null and (( ((paymentPurpose.toLowerCase().contains('целев') and paymentPurpose.toLowerCase().contains('фин')) and !paymentPurpose.toLowerCase().contains('пожертвован') and !paymentPurpose.toLowerCase().contains('уставн') and !paymentPurpose.toLowerCase().contains('благотвор')) or (payer != null and payer.account != null and (payer.account.startsWith('40703') or payer.account.startsWith('40817')) and ((paymentPurpose.toLowerCase().contains('предоставлен') or paymentPurpose.toLowerCase().contains('пред.') or paymentPurpose.toLowerCase().contains('перечислен')) and paymentPurpose.toLowerCase().contains('грант'))) or (payer != null and payer.name != null and (((paymentPurpose.toLowerCase().contains('предоставлен') or paymentPurpose.toLowerCase().contains('пред.') or paymentPurpose.toLowerCase().contains('перечислен')) and paymentPurpose.toLowerCase().contains('грант')) or paymentPurpose.toLowerCase().contains('grant') or paymentPurpose.toLowerCase().contains('endowment'))) or (payer != null and payer.inn != null and (payer.inn == '9000000109' or payer.inn == '9000000105' or payer.inn == '9000000093' or payer.inn == '7728131587' or payer.inn == '7724570128' or payer.inn == '7750005919' or payer.inn == '7750004150' or payer.inn == '7701058410' or payer.inn == '9710077036' or payer.inn == '7736004350' or payer.inn == '7728116275') and ((paymentPurpose.toLowerCase().contains('предоставлен') or paymentPurpose.toLowerCase().contains('пред.') or paymentPurpose.toLowerCase().contains('перечислен')) and paymentPurpose.toLowerCase().contains('грант')))))
```

## Test Cases

### Positive: TC-TARGETED_FINANCING_INCOMING_4_21_1-P-001
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Целевое финансирование на развитие"
**Expected:** ruleName="TARGETED_FINANCING_INCOMING_4_21_1", markupItems[0].taxBaseCode="5"

### Positive: TC-TARGETED_FINANCING_INCOMING_4_21_1-P-002
**Input:** cashFlowDirection=INCOMING, payer.account="40703810000000001234", paymentPurpose="Грант предоставлен"
**Expected:** ruleName="TARGETED_FINANCING_INCOMING_4_21_1", markupItems[0].taxBaseCode="5"

### Negative: TC-TARGETED_FINANCING_INCOMING_4_21_1-N-001
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Пожертвование на целевые цели"
**Expected:** rule not matched (contains 'пожертвован')