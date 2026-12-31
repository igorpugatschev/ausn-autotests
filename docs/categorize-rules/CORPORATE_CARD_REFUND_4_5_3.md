# CORPORATE_CARD_REFUND_4_5_3

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 67 |
| **Priority** | 4 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.5.3 |

## Condition (SpEl)
```
cashFlowDirection.name == 'INCOMING' and payer != null and payer.account != null and payer.account.startsWith('30232') and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('возврат','refund','reversal','отмена операции')
```

## Test Cases

### Positive: TC-CORPORATE_CARD_REFUND-P-001
**Input:** cashFlowDirection=INCOMING, payer.account="30232810000870003499", paymentPurpose="Возврат по карте"
**Expected:** ruleName="CORPORATE_CARD_REFUND_4_5_3", markupItems[0].taxBaseCode="5"

### Negative: TC-CORPORATE_CARD_REFUND-N-001
**Input:** cashFlowDirection=OUTGOING, payer.account="30232810000870003499", paymentPurpose="Возврат"
**Expected:** ruleName != "CORPORATE_CARD_REFUND_4_5_3"