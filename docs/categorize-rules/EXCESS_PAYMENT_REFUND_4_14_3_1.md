# EXCESS_PAYMENT_REFUND_4_14_3_1

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 14 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.14.3.1 |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING' and paymentPurpose != null and kbk != null and paymentPurpose.matchString('^[0-9]{20}.*') and paymentPurpose.containsAnyIgnoreCase('78 нк рф', 'возврат') and kbk.substringAnyIgnoreCase(13, 17, '2100', '2200', '3000', '2110', '2210', '3010', '2011', '2211', '3011', '2013', '2213', '3013')
```

## Test Cases

### Positive: TC-EXCESS_REFUND_1-P-001
**Input:** cashFlowDirection=INCOMING, kbk="18211621000000000100", paymentPurpose="90000000000004567890 возврат по ст.78 НК РФ"
**Expected:** ruleName="EXCESS_PAYMENT_REFUND_4_14_3_1", markupItems[0].taxBaseCode="5"