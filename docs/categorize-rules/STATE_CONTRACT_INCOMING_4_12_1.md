# STATE_CONTRACT_INCOMING_4_12_1

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 106 |
| **Priority** | 5 |
| **taxBaseCode** | 1 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.12.1 |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING' and payer != null and payer.account != null and payer.account.startsWith('03') and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('опл','дог','покупк','приобр','закуп','работ','поставка','услуг','по сч','сч.','счет №','счёт №','счет n','счёт n','счет номер','контр.','контракт','счф','с/ф','накл','упд') and !paymentPurpose.containsAnyIgnoreCase('возвр','возв.','грант','субсиди')
```

## Test Cases

### Positive: TC-STATE_CONTRACT_INCOMING-P-001
**Input:** cashFlowDirection=INCOMING, payer.account="03900000000000045678", paymentPurpose="Оплата по договору поставки №123"
**Expected:** ruleName="STATE_CONTRACT_INCOMING_4_12_1", markupItems[0].taxBaseCode="1"