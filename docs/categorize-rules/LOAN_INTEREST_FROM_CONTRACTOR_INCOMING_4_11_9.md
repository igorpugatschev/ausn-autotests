# LOAN_INTEREST_FROM_CONTRACTOR_INCOMING_4_11_9

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 80 |
| **Priority** | 6 |
| **taxBaseCode** | 1 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.11.9 |

## Condition (SpEl)
```
cashFlowDirection.name == 'INCOMING' and payer != null and payer.account != null and (payer.account.startsWith('407') or payer.account.startsWith('408') or payer.account.startsWith('30232') or payer.account.startsWith('30233')) and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('займ','заем','заём','ссуд') and (paymentPurpose.containsAnyIgnoreCase('процент') or paymentPurpose.containsAnyIgnoreCase('%'))
```

## Test Cases

### Positive: TC-LOAN_INTEREST_FROM_CONTRACTOR_INCOMING-P-001
**Input:** cashFlowDirection=INCOMING, payer.account="40702810000870003499", paymentPurpose="Получение процентов по займу"
**Expected:** ruleName="LOAN_INTEREST_FROM_CONTRACTOR_INCOMING_4_11_9", markupItems[0].taxBaseCode="1"