# SECURITY_DEPOSIT_INCOMING_4_18_1

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 109 |
| **Priority** | 4 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.18.1 |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING' and paymentPurpose != null and (paymentPurpose.containsAnyIgnoreCase('задаток','задатк','залог','обеспечит','страховой депозит','страхового депозит','обеспечение по контракту','обеспечения по контракту','обеспечение контракта','обеспечения контракта','обеспечение договора','обеспечения договора','гарантийный взнос','гарантийного взнос','гарантийный платеж','гарантийного платеж') or paymentPurpose.containsAllIgnoreCase('обеспечен','исполнения') or paymentPurpose.containsAllIgnoreCase('обеспечен','гарантийных обязательств') or paymentPurpose.containsAllIgnoreCase('гарантийные обязательств','контракт') or paymentPurpose.containsAllIgnoreCase('гарантийных обязательств','контракт')) and !paymentPurpose.containsAnyIgnoreCase('возврат','возвращ','оплата аренды','оплата по дог','в т.ч. залог','в т.ч. обеспечит','в т.ч. гарантийный взнос','в т.ч. гарантийного взнос','в т.ч. страховой депозит','в т.ч. страхового депозит','в т.ч. гарантийный платеж','в т.ч. гарантийного платеж',' и залог',' и обеспечит',' и гарантийный взнос',' и гарантийного взнос',' и гарантийный платеж',' и гарантийного платеж',' и страховой депозит',' и страхового депозит')
```

## Test Cases

### Positive: TC-SECURITY_DEPOSIT_IN-P-001
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Поступление залога по контракту"
**Expected:** ruleName="SECURITY_DEPOSIT_INCOMING_4_18_1", markupItems[0].taxBaseCode="5"