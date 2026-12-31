# LOAN_CREDIT_INCOMING_4_11_1

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 76 |
| **Priority** | 4 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.11.1 |

## Condition (SpEl)
```
cashFlowDirection.name == 'INCOMING' and payer != null and payer.account != null and (payer.account.startsWith('452') or payer.account.startsWith('454')) and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('кредит', 'ссуд', 'овердрафт', 'транш')
```

## Test Cases

### Positive: TC-LOAN_CREDIT_INCOMING-P-001
**Input:** cashFlowDirection=INCOMING, payer.account="45202810000870003499", paymentPurpose="Поступление кредита от банка"
**Expected:** ruleName="LOAN_CREDIT_INCOMING_4_11_1", markupItems[0].taxBaseCode="5"