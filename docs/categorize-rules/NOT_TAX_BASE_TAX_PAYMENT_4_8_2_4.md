# NOT_TAX_BASE_TAX_PAYMENT_4_8_2_4

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 21 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.8.2.4 |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and kbk != null and kbk.substring(0, 6) == '182103' and kbk.substring(13, 17) == '1000' and creatorStatus != null and creatorStatus != '02'
```

## Test Cases

### Positive: TC-NOT_TAX_BASE_TAX_PAYMENT_4_8_2_4-P-001
**Input:** cashFlowDirection=OUTGOING, kbk="18210301000011000100", creatorStatus="01"
**Expected:** ruleName="NOT_TAX_BASE_TAX_PAYMENT_4_8_2_4", markupItems[0].taxBaseCode="5"