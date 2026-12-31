# DEPOSIT_INTEREST_INCOMING_4_13_2

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 30 |
| **Priority** | 4 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.13.2 |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING' and payer != null and payer.account != null and (payer.account.startsWith('47426') or payer.account.startsWith('70606')) and paymentPurpose != null and (paymentPurpose.toLowerCase().contains('процент') or paymentPurpose.contains('%')) and recipient.inn.matches('^[0-9]{12}$')
```

## Test Cases

### Positive: TC-DEPOSIT_INTEREST-P-001
**Input:** cashFlowDirection=INCOMING, payer.account="47426810800870003499", paymentPurpose="Проценты по вкладу за январь", recipient.inn="900000000101"
**Expected:** ruleName="DEPOSIT_INTEREST_INCOMING_4_13_2", markupItems[0].taxBaseCode="5"