# LOAN_INTEREST_OUTGOING_4_11_2

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 72 |
| **Priority** | 6 |
| **taxBaseCode** | 3 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.11.2 |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and recipient != null and recipient.account != null and (recipient.account.startsWith('47427') or recipient.account.startsWith('45912') or recipient.account.startsWith('45914') or recipient.account.startsWith('47444')) and paymentPurpose != null and (paymentPurpose.containsAnyIgnoreCase('процент') or paymentPurpose.containsAnyIgnoreCase('%')) and paymentPurpose.containsAnyIgnoreCase('кредит')
```

## Test Cases

### Positive: TC-LOAN_INTEREST_OUTGOING-P-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="47427810800870003499", paymentPurpose="Уплата процентов по кредиту"
**Expected:** ruleName="LOAN_INTEREST_OUTGOING_4_11_2", markupItems[0].taxBaseCode="3"