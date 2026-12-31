# ACQ_REFUND_OUTGOING_FNS

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 61 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.5.4 |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and recipient != null and recipient.account != null and (recipient.account.startsWith('30232') or recipient.account.startsWith('30233')) and paymentPurpose != null and (paymentPurpose.containsAllIgnoreCase('возврат товара', 'терминал') or paymentPurpose.containsAllIgnoreCase('возврат покупки', 'мерчант') or paymentPurpose.toLowerCase().contains('возврат денежных средств по эквайринговым операциям') or paymentPurpose.containsAllIgnoreCase('refund', 'sbp'))
```

## Test Cases

### Positive: TC-ACQ_REFUND_OUTGOING-P-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="30232810000870003499", paymentPurpose="Возврат товара терминал"
**Expected:** ruleName="ACQ_REFUND_OUTGOING_FNS", markupItems[0].taxBaseCode="5"

### Negative: TC-ACQ_REFUND_OUTGOING-N-001
**Input:** cashFlowDirection=INCOMING, recipient.account="30232810000870003499", paymentPurpose="Возврат товара"
**Expected:** ruleName != "ACQ_REFUND_OUTGOING_FNS"