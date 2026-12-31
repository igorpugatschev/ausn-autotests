# NOT_TAX_BASE_TAX_PAYMENT_4_8_2_5

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 22 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.8.2.5 |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and kbk != null and (kbk == '18210202010061010160' or kbk == '18210202020061000160' or kbk == '18210202140061110160' or kbk == '18210202090071010160' or kbk == '18210202101081013160' or kbk == '18210202103081013160' or kbk == '18210202010061000160' or kbk == '18210202090071000160' or kbk == '18210202101081011160' or kbk == '18210202103081011160' or kbk == '18210202140061100160')
```

## Test Cases

### Positive: TC-NOT_TAX_BASE_TAX_PAYMENT_4_8_2_5-P-001
**Input:** cashFlowDirection=OUTGOING, kbk="18210202010061010160"
**Expected:** ruleName="NOT_TAX_BASE_TAX_PAYMENT_4_8_2_5", markupItems[0].taxBaseCode="5"