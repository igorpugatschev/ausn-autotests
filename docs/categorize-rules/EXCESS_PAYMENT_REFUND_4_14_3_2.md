# EXCESS_PAYMENT_REFUND_4_14_3_2

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 15 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.14.3.2 |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING' and paymentPurpose != null and kbk != null and paymentPurpose.matchString('^[0-9]{20}.*') and paymentPurpose.containsAnyIgnoreCase('78 нк рф', 'возврат') and kbk.substring(0, 13) == '1821160516001' and kbk.substring(17, 20) == '140' and (kbk.substring(13, 17) == '9000' or kbk.substringIntInRange(13, 17, 1, 21))
```

## Test Cases

### Positive: TC-EXCESS_REFUND_2-P-001
**Input:** cashFlowDirection=INCOMING, kbk="18211605160010000140", paymentPurpose="90000000000004567890 возврат штрафа по ст.78 НК РФ"
**Expected:** ruleName="EXCESS_PAYMENT_REFUND_4_14_3_2", markupItems[0].taxBaseCode="5"