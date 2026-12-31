# TAX_OVERPAYMENT_INTEREST_INCOMING_4_8_6

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 116 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.8.6 |

## Condition (SpEl)
```
cashFlowDirection.name == 'INCOMING' and kbk != null and kbk.length() >= 17 and kbk.substring(13, 17) == '5000'
```

## Test Cases

### Positive: TC-TAX_OVERPAYMENT_INTEREST-P-001
**Input:** cashFlowDirection=INCOMING, kbk="18210501000011000510"
**Expected:** ruleName="TAX_OVERPAYMENT_INTEREST_INCOMING_4_8_6", markupItems[0].taxBaseCode="5"