# OUTGOING_GOV_REALTY_PURCHASE_4_1_1

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 58 |
| **Priority** | 6 |
| **taxBaseCode** | 3 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.1.1 |

## Condition (SpEL)
```
cashFlowDirection.name == 'OUTGOING' and kbk != null and kbk.substring(3,6) == '114'
```

## Test Cases

### Positive: TC-OUTGOING_GOV_REALTY_PURCHASE_4_1_1-P-001
**Input:** cashFlowDirection=OUTGOING, kbk="90000000000004567" (substring 3,6 = 456)
**Expected:** ruleName="OUTGOING_GOV_REALTY_PURCHASE_4_1_1", markupItems[0].taxBaseCode="3"

### Negative: TC-OUTGOING_GOV_REALTY_PURCHASE_4_1_1-N-001
**Input:** cashFlowDirection=OUTGOING, kbk="90000000000004567" (kbk doesn't match pattern)
**Expected:** rule not matched (kbk substring(3,6) != '114')