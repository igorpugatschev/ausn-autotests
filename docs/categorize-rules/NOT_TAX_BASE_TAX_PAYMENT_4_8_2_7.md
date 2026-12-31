# NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 24 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.8.2.7 |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and kbk != null and kbk.substring(0, 4) == '1821' and kbk.substringAnyIgnoreCase(4, 8, '0501', '0503', '0504', '0506') and kbk.substring(13, 17) == '1000'
```

## Test Cases

### Positive: TC-NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7-P-001
**Input:** cashFlowDirection=OUTGOING, kbk="18210501000011000100"
**Expected:** ruleName="NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7", markupItems[0].taxBaseCode="5"