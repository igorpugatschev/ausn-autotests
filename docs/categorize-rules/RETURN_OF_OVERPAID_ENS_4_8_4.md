# RETURN_OF_OVERPAID_ENS_4_8_4

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 104 |
| **Priority** | 4 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.8.4 |

## Condition (SpEl)
```
cashFlowDirection.name == 'INCOMING' and paymentPurpose != null and paymentPurpose.matches('^[0-9]{20}.*') and paymentPurpose.containsAnyIgnoreCase('78 НК РФ','возврат') and kbk != null and kbk == '18201061201010000510'
```

## Test Cases

### Positive: TC-RETURN_OF_OVERPAID_ENS-P-001
**Input:** cashFlowDirection=INCOMING, paymentPurpose="90000000000004567890 возврат по ст. 78 НК РФ", kbk="18201061201010000510"
**Expected:** ruleName="RETURN_OF_OVERPAID_ENS_4_8_4", markupItems[0].taxBaseCode="5"