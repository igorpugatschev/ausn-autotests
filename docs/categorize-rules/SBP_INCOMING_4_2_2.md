# SBP_INCOMING_4_2_2

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 64 |
| **Priority** | 2 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.2.2 |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING' and paymentPurpose != null and ( (payer != null and payer.account != null and payer.account.startsWith('30233')) or (paymentPurpose.toLowerCase().contains('mid') and paymentPurpose.toLowerCase().contains('сбп') and paymentPurpose.toLowerCase().contains('c2b') and paymentPurpose.toLowerCase().contains('зачислен') and (paymentPurpose.toLowerCase().contains(' id ') or paymentPurpose.toLowerCase().contains(' id:') or paymentPurpose.toLowerCase().contains(' id'))) ) and ( (paymentPurpose.toLowerCase().contains('сбп')) or (paymentPurpose.toLowerCase().contains('покупка по qr коду')) or ( (paymentPurpose.toLowerCase().contains('поступление денежных средств(терминал:') and (paymentPurpose.toLowerCase().contains('card2card') or paymentPurpose.toLowerCase().contains('sbol'))) or paymentPurpose.matches('^[ ]*[Зз]а [0-9]{2}/[0-9]{2}/[0-9]{4}.*') ) ) and not (paymentPurpose.toLowerCase().contains('займ') or paymentPurpose.toLowerCase().contains('заем') ... и т.д.)
```

## Test Cases

### Positive: TC-SBP_INCOMING-P-001
**Input:** cashFlowDirection=INCOMING, payer.account="30233810000870003499", paymentPurpose="Зачисление средств по СБП"
**Expected:** ruleName="SBP_INCOMING_4_2_2", markupItems[0].taxBaseCode="5"

### Negative: TC-SBP_INCOMING-N-001
**Input:** cashFlowDirection=INCOMING, payer.account="40702810000870003499", paymentPurpose="Зачисление займа"
**Expected:** ruleName != "SBP_INCOMING_4_2_2"