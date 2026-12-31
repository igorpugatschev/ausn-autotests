# DEPOSIT_RETURN_INCOMING_4_18_6

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 110 |
| **Priority** | 6 |
| **taxBaseCode** | 4 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.18.6 |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING' and paymentPurpose != null and (paymentPurpose.containsAnyIgnoreCase('возврат') or paymentPurpose.containsAnyIgnoreCase('возвращ')) and (paymentPurpose.containsAnyIgnoreCase('задаток') or paymentPurpose.containsAnyIgnoreCase('задатк')) and !paymentPurpose.containsAnyIgnoreCase('залог','обеспечит','страховой депозит','страхового депозит','гарантийный взнос','гарантийного взнос','гарантийный платеж','гарантийного платеж') and !((paymentPurpose.containsAnyIgnoreCase('обеспечен') and paymentPurpose.containsAnyIgnoreCase('исполнения')) or (paymentPurpose.containsAnyIgnoreCase('обеспечен') and paymentPurpose.containsAnyIgnoreCase('участи')) or (paymentPurpose.containsAnyIgnoreCase('обеспечен') and paymentPurpose.containsAnyIgnoreCase('гарантийных обязательств')) or paymentPurpose.containsAnyIgnoreCase('обеспечение по гк') or paymentPurpose.containsAnyIgnoreCase('обеспечения по гк') or paymentPurpose.containsAnyIgnoreCase('обеспечение по контракту') or paymentPurpose.containsAnyIgnoreCase('обеспечения по контракту') or paymentPurpose.containsAnyIgnoreCase('обеспечение контракта') or paymentPurpose.containsAnyIgnoreCase('обеспечения контракта') or (paymentPurpose.containsAnyIgnoreCase('гарантийных обязательств') and paymentPurpose.containsAnyIgnoreCase('контракт')) or (paymentPurpose.containsAnyIgnoreCase('гарантийные обязательств') and paymentPurpose.containsAnyIgnoreCase('контракт')) or paymentPurpose.containsAnyIgnoreCase('обеспечение договора') or paymentPurpose.containsAnyIgnoreCase('обеспечения договора'))
```

## Test Cases

### Positive: TC-DEPOSIT_RETURN-P-001
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Возврат задатка от контрагента"
**Expected:** ruleName="DEPOSIT_RETURN_INCOMING_4_18_6", markupItems[0].taxBaseCode="4"