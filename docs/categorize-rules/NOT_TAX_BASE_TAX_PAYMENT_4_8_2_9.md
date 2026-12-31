# NOT_TAX_BASE_TAX_PAYMENT_4_8_2_9

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 26 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.8.2.9 |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and kbk != null and kbk == '18210605000021000110'
```

## Test Cases

### Positive: TC-NOT_TAX_BASE_TAX_PAYMENT_4_8_2_9-P-001
**Input:** cashFlowDirection=OUTGOING, kbk="18210605000021000110"
**Expected:** ruleName="NOT_TAX_BASE_TAX_PAYMENT_4_8_2_9", markupItems[0].taxBaseCode="5"