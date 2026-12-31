# DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 105 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.13.1 |

## Condition (SpEL)
```
(cashFlowDirection.name == 'INCOMING' or cashFlowDirection.name == 'OUTGOING') and payer != null and recipient != null and payer.inn != null and recipient.inn != null and payer.inn == recipient.inn and ((payer.account != null and (payer.account.startsWith('421') or payer.account.startsWith('423'))) or (recipient.account != null and (recipient.account.startsWith('421') or recipient.account.startsWith('423'))))
```

## Test Cases

### Positive: TC-DEPOSIT_TRANSFER-P-001
**Input:** cashFlowDirection=INCOMING, payer.inn=recipient.inn, payer.account="42102810800870003499", recipient.account="42301810800870003500"
**Expected:** ruleName="DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1", markupItems[0].taxBaseCode="5"