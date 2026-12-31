# FSSP_ENFORCEMENT_DEBT_WRITE_OFF_OUTGOING_4_17_2

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 247 |
| **Priority** | 5 |
| **enabled** | true |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and recipient != null and recipient.account != null and recipient.account.startsWith('03') and payer != null and inn != null and payer.inn == inn and operationType == '06' and paymentPurpose != null and ((paymentPurpose.containsAllIgnoreCase('пост', 'исп пр') or paymentPurpose.containsAnyIgnoreCase('ИП №', 'оплата задолженности по ИП') or paymentPurpose.containsAllIgnoreCase('исполнительно', 'производств') or paymentPurpose.containsAllIgnoreCase('исполнительн', 'лист') or paymentPurpose.matches('.*\\/\d{2}\\\d+-ИП.*')) and !((paymentPurpose.toLowerCase().contains('удержан') and paymentPurpose.toLowerCase().contains('с доход')) or paymentPurpose.toLowerCase().contains('удержание денежных средств') or paymentPurpose.toLowerCase().contains('алим') or (paymentPurpose.toLowerCase().contains('удержан') and paymentPurpose.toLowerCase().contains('зар') and paymentPurpose.toLowerCase().contains('плат')) or paymentPurpose.toLowerCase().contains('взыскание с доход')))
```

## Test Cases

### Positive: TC-FSSP_ENFORCEMENT_DEBT_WRITE_OFF_OUTGOING_4_17_2-P-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="03201110000012345678", operationType="06", paymentPurpose="Оплата задолженности по ИП №12345"
**Expected:** ruleName="FSSP_ENFORCEMENT_DEBT_WRITE_OFF_OUTGOING_4_17_2"

### Negative: TC-FSSP_ENFORCEMENT_DEBT_WRITE_OFF_OUTGOING_4_17_2-N-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="03201110000012345678", operationType="06", paymentPurpose="Удержание с дохода НДФЛ"
**Expected:** rule not matched (contains 'удержан с доход')
