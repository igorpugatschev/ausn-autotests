# NOT_TAX_BASE_TAX_PAYMENT_4_8_2_1

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 18 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.8.2.1 |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and kbk != null and kbk == '18210507000011000110'
```

## Test Cases

### Positive: TC-NOT_TAX_BASE_TAX_PAYMENT_4_8_2_1-P-001
**Input:** cashFlowDirection=OUTGOING, kbk="18210507000011000110"
**Expected:** ruleName="NOT_TAX_BASE_TAX_PAYMENT_4_8_2_1", markupItems[0].taxBaseCode="5"