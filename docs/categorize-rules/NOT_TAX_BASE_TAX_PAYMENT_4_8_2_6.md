# NOT_TAX_BASE_TAX_PAYMENT_4_8_2_6

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 23 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.8.2.6 |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and kbk != null and (kbk == '18210601010031000110' or kbk == '18210601020041000110' or kbk == '18210601020111000110' or kbk == '18210601020121000110' or kbk == '18210601020141000110' or kbk == '18210601030051000110' or kbk == '18210601030101000110' or kbk == '18210601030131000110' or kbk == '18210604012021000110' or kbk == '18210606041031000110' or kbk == '18210606042041000110' or kbk == '18210606042111000110' or kbk == '18210606042121000110' or kbk == '18210606042141000110' or kbk == '18210606043051000110' or kbk == '18210606043101000110' or kbk == '18210606043131000110')
```

## Test Cases

### Positive: TC-NOT_TAX_BASE_TAX_PAYMENT_4_8_2_6-P-001
**Input:** cashFlowDirection=OUTGOING, kbk="18210601010031000110"
**Expected:** ruleName="NOT_TAX_BASE_TAX_PAYMENT_4_8_2_6", markupItems[0].taxBaseCode="5"