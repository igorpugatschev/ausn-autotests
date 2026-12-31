# LOAN_INTEREST_TO_CONTRACTOR_OUTGOING_4_11_5

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 73 |
| **Priority** | 6 |
| **taxBaseCode** | 3 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.11.5 |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and recipient != null and recipient.account != null and (recipient.account.startsWith('407') or recipient.account.startsWith('408') or recipient.account.startsWith('30232') or recipient.account.startsWith('30233')) and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('займ','заем','заём','ссуд') and (paymentPurpose.containsAnyIgnoreCase('процент') or paymentPurpose.containsAnyIgnoreCase('%'))
```

## Test Cases

### Positive: TC-LOAN_INTEREST_TO_CONTRACTOR_OUTGOING-P-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="40702810000870003499", paymentPurpose="Уплата процентов по займу"
**Expected:** ruleName="LOAN_INTEREST_TO_CONTRACTOR_OUTGOING_4_11_5", markupItems[0].taxBaseCode="3"