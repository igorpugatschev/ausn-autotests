# NOT_TAX_BASE_TAX_PAYMENT_4_8_2_3

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 20 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.8.2.3 |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and kbk != null and kbk.substring(0, 8) == '18210101' and kbk.substring(13, 17) == '1000'
```

## Test Cases

### Positive: TC-NOT_TAX_BASE_TAX_PAYMENT_4_8_2_3-P-001
**Input:** cashFlowDirection=OUTGOING, kbk="18210101000011000100"
**Expected:** ruleName="NOT_TAX_BASE_TAX_PAYMENT_4_8_2_3", markupItems[0].taxBaseCode="5"