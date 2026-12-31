# OUTGOING_GOVERNMENT_GOODS_SERVICES_4_1_1

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 216 |
| **Priority** | 7 |
| **enabled** | true |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and recipient != null and recipient.account != null and recipient.account.startsWith('03') and paymentPurpose != null and (paymentPurpose.containsAnyIgnoreCase('оплата счета','оплата счёта','счет на оплату','счёт на оплату','счет №','счёт №','счет n','счёт n','счет номер','счёт номер','по счету №','по счёту №','по счету n','по счёту n','договор №','договор n','поставка','за охран','за услуги','плата за','счет-извещение') or paymentPurpose.containsAllIgnoreCase('оплата','по сч') or paymentPurpose.containsAllIgnoreCase('оплата','по дог') or paymentPurpose.containsAllIgnoreCase('оплата','с-но сч') or paymentPurpose.containsAllIgnoreCase('оплата','лиц','сч') or paymentPurpose.containsAllIgnoreCase('оплата','аванс') or paymentPurpose.containsAllIgnoreCase('услуг','дог') or paymentPurpose.containsAllIgnoreCase('услуг','сч') or paymentPurpose.containsAllIgnoreCase('работ','дог') or paymentPurpose.containsAllIgnoreCase('работ','сч')) and !paymentPurpose.containsAnyIgnoreCase('возврат','аренд','кап ремонт','залог','обеспечит','обеспечение по гк','обеспечение по контракту','обеспечения по контракту','обеспечение контракта','обеспечения контракта','гарантийный взнос','гарантийного взнос','гарантийный платеж','гарантийного платеж','задаток','задатк','пени','пеня','штраф','неустойк','санкци') and !paymentPurpose.containsAllIgnoreCase('обеспечен','исполнения') and !paymentPurpose.containsAllIgnoreCase('обеспечен','участи') and !paymentPurpose.containsAllIgnoreCase('обеспечен','гарантийных обязательств') and !paymentPurpose.containsAllIgnoreCase('гарантийные обязательств','контракт') and !paymentPurpose.containsAllIgnoreCase('гарантийных обязательств','контракт') and !paymentPurpose.containsAllIgnoreCase('обеспечение','договора')
```

## Test Cases

### Positive: TC-OUTGOING_GOVERNMENT_GOODS_SERVICES_4_1_1-P-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="03201110000012345678", paymentPurpose="Оплата счета №123"
**Expected:** ruleName="OUTGOING_GOVERNMENT_GOODS_SERVICES_4_1_1"

### Negative: TC-OUTGOING_GOVERNMENT_GOODS_SERVICES_4_1_1-N-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="03201110000012345678", paymentPurpose="Возврат обеспечения по контракту"
**Expected:** rule not matched (contains 'обеспечение по контракту')
