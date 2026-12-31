# DIVIDENDS_OUTGOING_4_19_1

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 86 |
| **Priority** | 8 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.19.1 |

## Condition (SpEL)
```
cashFlowDirection.name == 'OUTGOING' and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('дивиденд') and !paymentPurpose.containsAnyIgnoreCase('ндфл','на доходы физических лиц','на доходы физлиц') and kbk == null
```

## Test Cases

### Positive: TC-DIVIDENDS_OUTGOING_4_19_1-P-001
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Выплата дивидендов учредителю", kbk=null
**Expected:** ruleName="DIVIDENDS_OUTGOING_4_19_1", markupItems[0].taxBaseCode="5"

### Positive: TC-DIVIDENDS_OUTGOING_4_19_1-P-002
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Дивиденды за 2025 год", kbk=null
**Expected:** ruleName="DIVIDENDS_OUTGOING_4_19_1", markupItems[0].taxBaseCode="5"

### Negative: TC-DIVIDENDS_OUTGOING_4_19_1-N-001
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Выплата дивидендов", kbk="90000000000004567"
**Expected:** rule not matched (kbk not null)

### Negative: TC-DIVIDENDS_OUTGOING_4_19_1-N-002
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Дивиденды, удержан НДФЛ", kbk=null
**Expected:** rule not matched (contains НДФЛ)

### Negative: TC-DIVIDENDS_OUTGOING_4_19_1-N-003
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Дивиденды", kbk=null
**Expected:** rule not matched (INCOMING direction)