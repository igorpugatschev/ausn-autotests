# INCOMING_VAT_SPLIT_4_1_2

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 69 |
| **Priority** | 6 |
| **taxBaseCode** | 5 and 1 (split) |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.1.2 |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING' and payer != null and payer.account != null and (payer.account.startsWith('407') or payer.account.startsWith('40802') or payer.account.startsWith('40804') or payer.account.startsWith('60311') or payer.account.startsWith('60312')) and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('оплат','по счет','по счёту','договор','услуг','товар','акт','наклад','упд','подряд') and !paymentPurpose.containsAnyIgnoreCase('возврат','залог','обеспеч','штраф','пени','неустойк','санкци') and paymentPurpose.containsAnyIgnoreCase('в т.ч. ндс','в том числе ндс','вт.ч.ндс','включая ндс','в т.ч ндс','в тч ндс','в т ч ндс','в т. ч. ндс','в т. ч ндс','в т. ч. нсд','в т. ч нсд')
```

## Test Cases

### Positive: TC-INCOMING_VAT_SPLIT_4_1_2-P-001
**Input:** cashFlowDirection=INCOMING, payer.account="40702810000123456789", paymentPurpose="Оплата за товар, в т.ч. НДС"
**Expected:** ruleName="INCOMING_VAT_SPLIT_4_1_2", markupItems[0].taxBaseCode="5" (VAT), markupItems[1].taxBaseCode="1" (net)

### Negative: TC-INCOMING_VAT_SPLIT_4_1_2-N-001
**Input:** cashFlowDirection=INCOMING, payer.account="40702810000123456789", paymentPurpose="Оплата за товар без НДС"
**Expected:** rule not matched (no VAT marker)