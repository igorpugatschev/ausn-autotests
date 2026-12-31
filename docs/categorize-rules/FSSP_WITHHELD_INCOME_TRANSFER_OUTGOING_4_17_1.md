# FSSP_WITHHELD_INCOME_TRANSFER_OUTGOING_4_17_1

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 239 |
| **Priority** | 5 |
| **enabled** | true |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and recipient != null and recipient.account != null and recipient.account.startsWith('03') and paymentPurpose != null and (((paymentPurpose.toLowerCase().contains('удержан') and paymentPurpose.toLowerCase().contains('с доход')) or paymentPurpose.toLowerCase().contains('удержание денежных средств') or paymentPurpose.toLowerCase().contains('алим') or (paymentPurpose.toLowerCase().contains('удержан') and paymentPurpose.toLowerCase().contains('зар') and paymentPurpose.toLowerCase().contains('плат')) or paymentPurpose.toLowerCase().contains('взыскание с доход')) or (paymentPurpose.containsAllIgnoreCase('доход', 'ндфл') and (paymentPurpose.containsAnyIgnoreCase('исполнительное производство', 'постановлени') or paymentPurpose.matches('.*\\/\d{2}\\\d+-ИП.*') or paymentPurpose.containsAnyIgnoreCase('ИП №')) and paymentPurpose.containsAnyIgnoreCase('оплата в пользу', 'от ') and operationType != '06' and payer != null and payer.inn != null and payer.inn == inn))
```

## Test Cases

### Positive: TC-FSSP_WITHHELD_INCOME_TRANSFER_OUTGOING_4_17_1-P-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="03201110000012345678", paymentPurpose="Удержание с дохода НДФЛ"
**Expected:** ruleName="FSSP_WITHHELD_INCOME_TRANSFER_OUTGOING_4_17_1"

### Positive: TC-FSSP_WITHHELD_INCOME_TRANSFER_OUTGOING_4_17_1-P-002
**Input:** cashFlowDirection=OUTGOING, recipient.account="03201110000012345678", operationType="01", payer.inn="9000000002", inn="9000000002", paymentPurpose="Доход НДФЛ исполнительное производство №12345 от"
**Expected:** ruleName="FSSP_WITHHELD_INCOME_TRANSFER_OUTGOING_4_17_1"

### Negative: TC-FSSP_WITHHELD_INCOME_TRANSFER_OUTGOING_4_17_1-N-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="03201110000012345678", operationType="06", payer.inn="9000000002", inn="9000000002", paymentPurpose="Доход НДФЛ"
**Expected:** rule not matched (operationType == '06')
