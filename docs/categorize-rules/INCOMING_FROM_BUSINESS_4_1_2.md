# INCOMING_FROM_BUSINESS_4_1_2

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 70 |
| **Priority** | 7 |
| **taxBaseCode** | 1 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.1.2 |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING' and payer != null and recipient != null and payer.inn != null and recipient.inn != null and payer.inn != recipient.inn and payer.account != null and (payer.account.startsWith('407') or payer.account.startsWith('40802') or payer.account.startsWith('40804') or payer.account.startsWith('40823') or payer.account.startsWith('60311') or payer.account.startsWith('60312')) and paymentPurpose != null and (paymentPurpose.containsAnyIgnoreCase('оплат','по счет','по счёту','договор','услуг','товар','акт','наклад','упд','подряд','оплата за','по счету','оплата по дог','платеж по дог','аванс по дог','аренд','счет-фактур','счёт-фактур','по накл','сч на оплату','за услуг','за товар','за разработку','оплата по акту') or paymentPurpose.containsAllIgnoreCase('счёт', 'оплат') or paymentPurpose.containsAllIgnoreCase('счет', 'оплат') or paymentPurpose.containsAllIgnoreCase('оплат', 'услуг') or paymentPurpose.containsAllIgnoreCase('оплат', 'товар') or paymentPurpose.containsAllIgnoreCase('оплат', 'накл') or paymentPurpose.containsAllIgnoreCase('опл', 'по сч') or paymentPurpose.containsAllIgnoreCase('опл', 'тн') or paymentPurpose.containsAllIgnoreCase('опл', 'с/ф') or paymentPurpose.containsAllIgnoreCase('опл', 'сф') or paymentPurpose.containsAllIgnoreCase('дог', 'подряд') or paymentPurpose.containsAllIgnoreCase('опл', 'сч-ф') or paymentPurpose.containsAllIgnoreCase('оплат', 'упд') or paymentPurpose.containsAllIgnoreCase('оплат', 'работ') or paymentPurpose.containsAllIgnoreCase('транспортн', 'услуг')) and !paymentPurpose.containsAnyIgnoreCase('возврат','залог','обеспеч','обеспечит','штраф','пени','неустойк','санкци','займ','заем','заём','ссуд','кредит','лизинг','возвр','на оплату налогов','заработн','задаток','задатк','депозит','обеспечения по контракту','обеспечение по контракту','обеспечение контракта','обеспечения контракта','обеспечение договора','обеспечения договора','гарантийный взнос','гарантийного взнос','гарантийный платеж','гарантийного платеж') and !paymentPurpose.containsAllIgnoreCase('агентск', 'договор') and !paymentPurpose.containsAllIgnoreCase('обеспечен', 'исполнения') and !paymentPurpose.containsAllIgnoreCase('обеспечен', 'гарантийных обязательств') and !paymentPurpose.containsAllIgnoreCase('гарантийных обязательств', 'контракт') and !paymentPurpose.containsAllIgnoreCase('гарантийные обязательств', 'контракт')
```

## Test Cases

### Positive: TC-INCOMING_FROM_BUSINESS_4_1_2-P-001
**Input:** cashFlowDirection=INCOMING, payer.account="40702810000123456789", paymentPurpose="Оплата за товар"
**Expected:** ruleName="INCOMING_FROM_BUSINESS_4_1_2", markupItems[0].taxBaseCode="1"

### Positive: TC-INCOMING_FROM_BUSINESS_4_1_2-P-002
**Input:** cashFlowDirection=INCOMING, payer.account="60312810000000001234", paymentPurpose="По счёту за услуги"
**Expected:** ruleName="INCOMING_FROM_BUSINESS_4_1_2", markupItems[0].taxBaseCode="1"

### Negative: TC-INCOMING_FROM_BUSINESS_4_1_2-N-001
**Input:** cashFlowDirection=INCOMING, payer.account="40817900000000000045", paymentPurpose="Оплата за товар" (same INN)
**Expected:** rule not matched (payer.inn == recipient.inn)