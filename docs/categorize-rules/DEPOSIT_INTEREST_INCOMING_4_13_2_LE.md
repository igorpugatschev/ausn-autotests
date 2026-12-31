# DEPOSIT_INTEREST_INCOMING_4_13_2_LE

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 97 |
| **Priority** | 3 |
| **taxBaseCode** | 1 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.13.2 |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING' and payer != null and payer.account != null and (payer.account.startsWith('47426') or payer.account.startsWith('70606')) and paymentPurpose != null and (paymentPurpose.containsAnyIgnoreCase('процент') or paymentPurpose.containsAnyIgnoreCase('%')) and recipient != null and recipient.inn != null and recipient.inn.matches('^[0-9]{10}$')
```

## Test Cases

### Positive: TC-DEPOSIT_INTEREST_LE-P-001
**Input:** cashFlowDirection=INCOMING, payer.account="47426810800870003499", paymentPurpose="Проценты по депозиту за январь", recipient.inn="9000000100"
**Expected:** ruleName="DEPOSIT_INTEREST_INCOMING_4_13_2_LE", markupItems[0].taxBaseCode="1"