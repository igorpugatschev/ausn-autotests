# NOT_TAX_BASE_TAX_PAYMENT_4_8_2_2

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 19 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.8.2.2 |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and kbk != null and kbk.substringAnyIgnoreCase(0, 10, '1821010202', '1821010203', '1821010204', '1821010205', '1821010206', '1821010207', '1821010208', '1821010209', '1821010210', '1821010211', '1821010212') and kbk.substring(13, 17) == '1000'
```

## Test Cases

### Positive: TC-NOT_TAX_BASE_TAX_PAYMENT_4_8_2_2-P-001
**Input:** cashFlowDirection=OUTGOING, kbk="18210102020011000100"
**Expected:** ruleName="NOT_TAX_BASE_TAX_PAYMENT_4_8_2_2", markupItems[0].taxBaseCode="5"