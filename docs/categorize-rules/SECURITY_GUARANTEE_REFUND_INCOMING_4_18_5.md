# SECURITY_GUARANTEE_REFUND_INCOMING_4_18_5

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 85 |
| **Priority** | 4 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.18.5 |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING' and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('возврат','возвращ') and !paymentPurpose.containsAnyIgnoreCase('задаток','задатк') and (paymentPurpose.containsAnyIgnoreCase('залог','обеспечит','страховой депозит','страхового депозита','обеспечение по гк','обеспечения по гк','обеспечение по контракту','обеспечения по контракту','обеспечение контракта','обеспечения контракта','обеспечение договора','обеспечения договора','гарантийный взнос','гарантийного взнос','гарантийный платеж','гарантийного платеж') or paymentPurpose.containsAllIgnoreCase('обеспечен','исполнения') or paymentPurpose.containsAllIgnoreCase('обеспечен','участи') or paymentPurpose.containsAllIgnoreCase('обеспечен','гарантийных обязательств') or paymentPurpose.containsAllIgnoreCase('гарантийных обязательств','контракт') or paymentPurpose.containsAllIgnoreCase('гарантийные обязательств','контракт'))
```

## Test Cases

### Positive: TC-GUARANTEE_REFUND-P-001
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Возврат обеспечения по госконтракту"
**Expected:** ruleName="SECURITY_GUARANTEE_REFUND_INCOMING_4_18_5", markupItems[0].taxBaseCode="5"