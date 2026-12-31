# OUTGOING_RETURN_OF_INCOME_4_5_1

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 96 |
| **Priority** | 5 |
| **taxBaseCode** | 5, 2 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.5.1 |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and recipient != null and recipient.account != null and (recipient.account.startsWith('407') or recipient.account.startsWith('408')) and paymentPurpose != null and (paymentPurpose.containsAnyIgnoreCase('возврат денежных средств','возврат средств','возврат дс','возврат оплат','возврат платежа','возврат без ндс','возврат в т.ч. ндс','возврат в т.ч ндс','возврат в тч ндс','возврат в т ч ндс','возврат в т. ч. ндс','возврат в т. ч ндс','возврат в т. ч. нсд','возврат в т. ч нсд','возврат по ','возврат за ','возврат аванса') or (paymentPurpose.containsIgnoreCase('возврат') and paymentPurpose.containsAnyIgnoreCase('по письму','согласно письм','по заявлению','согласно заявлени','по причине','на основании','в связи с'))) and !paymentPurpose.containsAnyIgnoreCase('ошибочно','излишне','лишн','возврат переплат','акту сверки','акта сверки','договору цессии','договора цессии','по авансовому отчету','займ','заем','заём','ссуд')
```

## Test Cases

### Positive: TC-OUTGOING_RETURN_OF_INCOME-P-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="40702810000870003499", paymentPurpose="Возврат денежных средств за товар"
**Expected:** ruleName="OUTGOING_RETURN_OF_INCOME_4_5_1", markupItems[0].taxBaseCode="5", markupItems[1].taxBaseCode="2"

### Negative: TC-OUTGOING_RETURN_OF_INCOME-N-001
**Input:** cashFlowDirection=INCOMING, recipient.account="40702810000870003499", paymentPurpose="Возврат средств"
**Expected:** ruleName != "OUTGOING_RETURN_OF_INCOME_4_5_1"