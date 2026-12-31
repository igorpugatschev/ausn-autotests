# SECURITY_DEPOSIT_REFUND_OUTGOING_4_18_2

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 83 |
| **Priority** | 4 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.18.2 |

## Condition (SpEL)
```
cashFlowDirection.name == 'OUTGOING' and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('возврат','возвращ') and (paymentPurpose.containsAnyIgnoreCase('задаток','задатк','залог','обеспечит','страховой депозит','страхового депозита','обеспечение по контракту','обеспечения по контракту','обеспечение контракта','обеспечения контракта','обеспечение договора','обеспечения договора','гарантийный взнос','гарантийного взнос','гарантийный платеж','гарантийного платеж') or paymentPurpose.containsAllIgnoreCase('обеспечен','исполнения') or paymentPurpose.containsAllIgnoreCase('обеспечен','гарантийных обязательств') or paymentPurpose.containsAllIgnoreCase('гарантийные обязательств','контракт') or paymentPurpose.containsAllIgnoreCase('гарантийных обязательств','контракт'))
```

## Test Cases

### Positive: TC-SECURITY_DEPOSIT_REFUND-P-001
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Возврат залога по контракту"
**Expected:** ruleName="SECURITY_DEPOSIT_REFUND_OUTGOING_4_18_2", markupItems[0].taxBaseCode="5"