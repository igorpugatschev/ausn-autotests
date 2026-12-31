# NOT_TAX_BASE_TAX_PAYMENT_4_8_2_10

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 27 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.8.2.10 |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and kbk != null and kbk.substring(3, 6) == '109'
```

## Test Cases

### Positive: TC-NOT_TAX_BASE_TAX_PAYMENT_4_8_2_10-P-001
**Input:** cashFlowDirection=OUTGOING, kbk="18210901000011000100"
**Expected:** ruleName="NOT_TAX_BASE_TAX_PAYMENT_4_8_2_10", markupItems[0].taxBaseCode="5"