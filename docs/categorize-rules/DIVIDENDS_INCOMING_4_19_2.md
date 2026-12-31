# DIVIDENDS_INCOMING_4_19_2

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 87 |
| **Priority** | 8 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.19.2 |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING' and payer != null and payer.account != null and ((payer.account.startsWith('407') and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('дивиденд')) or ((payer.account.startsWith('30111') or payer.account.matches('^[A-Z].*')) and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('dividend')))
```

## Test Cases

### Positive: TC-DIVIDENDS_INCOMING_4_19_2-P-001
**Input:** cashFlowDirection=INCOMING, payer.account="40702810000870003499", paymentPurpose="Дивиденды за 2025 год"
**Expected:** ruleName="DIVIDENDS_INCOMING_4_19_2", markupItems[0].taxBaseCode="5"

### Positive: TC-DIVIDENDS_INCOMING_4_19_2-P-002
**Input:** cashFlowDirection=INCOMING, payer.account="30111810400000001234", paymentPurpose="dividend payment"
**Expected:** ruleName="DIVIDENDS_INCOMING_4_19_2", markupItems[0].taxBaseCode="5"

### Positive: TC-DIVIDENDS_INCOMING_4_19_2-P-003
**Input:** cashFlowDirection=INCOMING, payer.account="DE89370400440532013000", paymentPurpose="Dividend from abroad"
**Expected:** ruleName="DIVIDENDS_INCOMING_4_19_2", markupItems[0].taxBaseCode="5"

### Negative: TC-DIVIDENDS_INCOMING_4_19_2-N-001
**Input:** cashFlowDirection=OUTGOING, payer.account="40702810000870003499", paymentPurpose="Дивиденды"
**Expected:** rule not matched (OUTGOING direction)