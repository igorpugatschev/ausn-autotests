# TAXES_FEES_REFUND_4_8_5

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 114 |
| **Priority** | 3 |
| **taxBaseCode** | 4 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.8.5 |

## Condition (SpEl)
```
cashFlowDirection.name == 'INCOMING' and paymentPurpose != null and kbk != null and paymentPurpose.matches('^\d{20}.*') and ((paymentPurpose.toLowerCase().contains('возврат') and (kbk == '15310401000011000110' or kbk.substring(3,6) == '108' or (kbk.substring(0,6) == '153110' and kbk.substring(13,17) == '1000') or kbk == '79710212000061000160' or kbk.substringAnyIgnoreCase(3, 8, '11501','11502','11503','11504','11505','11506','11507','11508'))) or ((paymentPurpose.toUpperCase().contains('78 НК РФ') or paymentPurpose.toLowerCase().contains('возврат')) and kbk.substringAnyIgnoreCase(0, 20, '18210704010011000110','18210704020011000110','18210704030011000110','04811201010016000120','04811201030016000120','04811201041016000120','04811201070016000120','04811201010017000120','04811201030017000120','04811201041017000120','04811201070017000120','04811208010016000120','18211202030011000120','18211202080011000120','07611203000016000120','07611203000017000120','15311208000011000120','18211208000012000120','15311208000013000120','15311208000015000120','18211208000016000120','15311208000017000120','05211205010016000120','05211205010017000120')))
```

## Test Cases

### Positive: TC-TAXES_FEES_REFUND-P-001
**Input:** cashFlowDirection=INCOMING, paymentPurpose="90000000000004567890 возврат пошлины", kbk="15310401000011000110"
**Expected:** ruleName="TAXES_FEES_REFUND_4_8_5", markupItems[0].taxBaseCode="4"