# SECURITY_DEPOSIT_OUTGOING_4_18_3

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 218 |
| **Priority** | 7 |
| **enabled** | true |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and paymentPurpose != null and (paymentPurpose.containsAnyIgnoreCase('залог','обеспечит','страховой депозит','страхового депозит','обеспечение по гк','обеспечения по гк','обеспечение по контракту','обеспечения по контракту','обеспечение контракта','обеспечения контракта','обеспечение договора','обеспечения договора','гарантийный взнос','гарантийного взнос','гарантийный платеж','гарантийного платеж') or paymentPurpose.containsAllIgnoreCase('обеспечен','исполнения') or paymentPurpose.containsAllIgnoreCase('обеспечен','участи') or paymentPurpose.containsAllIgnoreCase('обеспечен','гарантийных обязательств') or paymentPurpose.containsAllIgnoreCase('гарантийные обязательств','контракт') or paymentPurpose.containsAllIgnoreCase('гарантийных обязательств','контракт')) and !paymentPurpose.containsAnyIgnoreCase('возврат','возвращ','задаток','задатк','оплата аренды','оплата по дог','в т.ч. залог','в т.ч. обеспечит','в т.ч. гарантийный взнос','в т.ч. гарантийного взнос','в т.ч. страховой депозит','в т.ч. страхового депозит','в т.ч. гарантийный платеж','в т.ч. гарантийного платеж','и залог','и обеспечит',' и грантийный взнос',' и грантийного взнос',' и гарантийный платеж',' и гарантийного платеж',' и страховой депозит',' и страхового депозит')
```

## Test Cases

### Positive: TC-SECURITY_DEPOSIT_OUTGOING_4_18_3-P-001
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Залог обеспечения по контракту"
**Expected:** ruleName="SECURITY_DEPOSIT_OUTGOING_4_18_3"

### Negative: TC-SECURITY_DEPOSIT_OUTGOING_4_18_3-N-001
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Возврат залога"
**Expected:** rule not matched (contains 'возврат')
