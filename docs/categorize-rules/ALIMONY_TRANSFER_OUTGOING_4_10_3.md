# ALIMONY_TRANSFER_OUTGOING_4_10_3

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 229 |
| **Priority** | 4 |
| **enabled** | true |

## Condition (SpEL)
```
cashFlowDirection.name == 'OUTGOING' and recipient != null and recipient.account != null and (recipient.account.startsWith('40817') or recipient.account.startsWith('40820') or recipient.account.startsWith('30232')) and paymentPurpose != null and paymentPurpose.toLowerCase().contains('алимент') and payer != null and recipient != null and payer.inn != null and recipient.inn != null and payer.inn != recipient.inn
```

## Test Cases

### Positive: TC-ALIMONY_TRANSFER_OUTGOING_4_10_3-P-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="40817810000012345678", paymentPurpose="Перечисление алиментов"
**Expected:** ruleName="ALIMONY_TRANSFER_OUTGOING_4_10_3"

### Positive: TC-ALIMONY_TRANSFER_OUTGOING_4_10_3-P-002
**Input:** cashFlowDirection=OUTGOING, recipient.account="40820100900000000212", paymentPurpose="Алименты на содержание"
**Expected:** ruleName="ALIMONY_TRANSFER_OUTGOING_4_10_3"

### Negative: TC-ALIMONY_TRANSFER_OUTGOING_4_10_3-N-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="40817100900000000212", paymentPurpose="Оплата за товар"
**Expected:** rule not matched (no 'алимент' in paymentPurpose)
