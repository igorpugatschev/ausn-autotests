# EXCESS_PAYMENT_REFUND_4_14_3_3

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 16 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.14.3.3 |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING' and paymentPurpose != null and kbk != null and paymentPurpose.matchString('^[0-9]{20}.*') and paymentPurpose.containsAnyIgnoreCase('78 нк рф', 'возврат') and (kbk == '39211607090060000140' or kbk == '39311607090070000140' or kbk == '39411607090080000140' and kbk == '39511607090090000140')
```

## Test Cases

### Positive: TC-EXCESS_REFUND_3-P-001
**Input:** cashFlowDirection=INCOMING, kbk="39211607090060000140", paymentPurpose="90000000000004567890 возврат штрафа ПФР"
**Expected:** ruleName="EXCESS_PAYMENT_REFUND_4_14_3_3", markupItems[0].taxBaseCode="5"