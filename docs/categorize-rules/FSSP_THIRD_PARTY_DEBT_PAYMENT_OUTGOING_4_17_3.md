# FSSP_THIRD_PARTY_DEBT_PAYMENT_OUTGOING_4_17_3

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 251 |
| **Priority** | 6 |
| **enabled** | true |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and recipient != null and recipient.account != null and recipient.account.startsWith('03') and payer != null and payer.inn != null and inn != null and payer.inn != inn and paymentPurpose != null and ((paymentPurpose.containsAllIgnoreCase('пост', 'исп пр') or paymentPurpose.containsAnyIgnoreCase('ИП №', 'оплата задолженности по ИП') or paymentPurpose.containsAllIgnoreCase('исполнительно', 'производств') or paymentPurpose.containsAllIgnoreCase('исполнительн', 'лист') or paymentPurpose.matches('.*\\/\d{2}\\\d+-ИП.*')) and !((paymentPurpose.toLowerCase().contains('удержан') and paymentPurpose.toLowerCase().contains('с доход')) or paymentPurpose.toLowerCase().contains('удержание денежных средств') or paymentPurpose.toLowerCase().contains('алим') or (paymentPurpose.toLowerCase().contains('удержан') and paymentPurpose.toLowerCase().contains('зар') and paymentPurpose.toLowerCase().contains('плат')) or paymentPurpose.toLowerCase().contains('взыскание с доход')))
```

## Test Cases

### Positive: TC-FSSP_THIRD_PARTY_DEBT_PAYMENT_OUTGOING_4_17_3-P-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="03201110000012345678", payer.inn="9000000002", inn="0987654321", paymentPurpose="Оплата задолженности по ИП №12345 в пользу"
**Expected:** ruleName="FSSP_THIRD_PARTY_DEBT_PAYMENT_OUTGOING_4_17_3"

### Negative: TC-FSSP_THIRD_PARTY_DEBT_PAYMENT_OUTGOING_4_17_3-N-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="03201110000012345678", payer.inn="9000000002", inn="9000000002", paymentPurpose="Оплата задолженности по ИП"
**Expected:** rule not matched (payer.inn == inn, third party condition fails)
