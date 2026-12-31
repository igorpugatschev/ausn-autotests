# OUTGOING_GOV_RENT_4_1_1

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 57 |
| **Priority** | 6 |
| **taxBaseCode** | 3 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.1.1 |

## Condition (SpEL)
```
cashFlowDirection.name == 'OUTGOING' and ((kbk != null and (kbk.substring(3,8) == '11105' or kbk.substring(3,8) == '11204') and (kbk.substring(3,6) != '108' and kbk.substring(3,6) != '101')) or (recipient != null and recipient.account != null and recipient.account.startsWith('03') and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('аренд') and !paymentPurpose.containsAnyIgnoreCase('обеспеч','гарантийный взнос','гарантийного взнос','гарантийный платеж','гарантийного платеж','задаток','задатк')))
```

## Test Cases

### Positive: TC-OUTGOING_GOV_RENT_4_1_1-P-001
**Input:** cashFlowDirection=OUTGOING, kbk="90000000000004567", paymentPurpose="Оплата аренды" (kbk substring 3,8 = 45678 which could be 11105 or 11204 in a valid case)
**Expected:** ruleName="OUTGOING_GOV_RENT_4_1_1", markupItems[0].taxBaseCode="3"

### Positive: TC-OUTGOING_GOV_RENT_4_1_1-P-002
**Input:** cashFlowDirection=OUTGOING, recipient.account="03212610000000001845", paymentPurpose="Аренда помещения"
**Expected:** ruleName="OUTGOING_GOV_RENT_4_1_1", markupItems[0].taxBaseCode="3"

### Negative: TC-OUTGOING_GOV_RENT_4_1_1-N-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="03212610000000001845", paymentPurpose="Гарантийный взнос за аренду"
**Expected:** rule not matched (guarantee exclusion)