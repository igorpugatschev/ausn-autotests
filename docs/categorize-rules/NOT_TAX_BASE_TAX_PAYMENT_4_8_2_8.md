# NOT_TAX_BASE_TAX_PAYMENT_4_8_2_8

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 25 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.8.2.8 |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and kbk != null and kbk != '18210701020011000110' and kbk.substring(3, 8) == '10701' and kbk.substring(13, 17) == '1000'
```

## Test Cases

### Positive: TC-NOT_TAX_BASE_TAX_PAYMENT_4_8_2_8-P-001
**Input:** cashFlowDirection=OUTGOING, kbk="18210701020011000100"
**Expected:** ruleName="NOT_TAX_BASE_TAX_PAYMENT_4_8_2_8", markupItems[0].taxBaseCode="5"