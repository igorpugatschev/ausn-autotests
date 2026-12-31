# SIMPLE_INCOMING

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 3 |
| **Priority** | 10 |
| **taxBaseCode** | 1 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | Fallback |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING'
```

## Description
Fallback rule that matches ANY incoming cash flow regardless of payment purpose, account, or other attributes. Used when no other more specific rule matches.

## Test Cases

### Positive: TC-SIMPLE_INCOMING-P-001
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Поступление от покупателя"
**Expected:** ruleName="SIMPLE_INCOMING", markupItems[0].taxBaseCode="1"

### Positive: TC-SIMPLE_INCOMING-P-002
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Перевод от контрагента"
**Expected:** ruleName="SIMPLE_INCOMING", markupItems[0].taxBaseCode="1"

### Positive: TC-SIMPLE_INCOMING-P-003
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Поступление денежных средств"
**Expected:** ruleName="SIMPLE_INCOMING", markupItems[0].taxBaseCode="1"

### Positive: TC-SIMPLE_INCOMING-P-004
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Поступление собственных средств"
**Expected:** ruleName="SIMPLE_INCOMING", markupItems[0].taxBaseCode="1"

### Positive: TC-SIMPLE_INCOMING-P-005
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Между своими расчетными счетами"
**Expected:** ruleName="SIMPLE_INCOMING", markupItems[0].taxBaseCode="1"

### Positive: TC-SIMPLE_INCOMING-P-006
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Техническое зачисление"
**Expected:** ruleName="SIMPLE_INCOMING", markupItems[0].taxBaseCode="1"

### Positive: TC-SIMPLE_INCOMING-P-007
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Инкассация выручки"
**Expected:** ruleName="SIMPLE_INCOMING", markupItems[0].taxBaseCode="1"

### Positive: TC-SIMPLE_INCOMING-P-008
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Внесение наличных денежных средств на расчетный счет"
**Expected:** ruleName="SIMPLE_INCOMING", markupItems[0].taxBaseCode="1"

### Boundary: TC-SIMPLE_INCOMING-B-001
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Поступление"
**Expected:** ruleName="SIMPLE_INCOMING", markupItems[0].taxBaseCode="1"

### Boundary: TC-SIMPLE_INCOMING-B-002
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Поступление" (short)
**Expected:** ruleName="SIMPLE_INCOMING", markupItems[0].taxBaseCode="1"

### Boundary: TC-SIMPLE_INCOMING-B-003
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Поступление" (minimal)
**Expected:** ruleName="SIMPLE_INCOMING", markupItems[0].taxBaseCode="1"

### Boundary: TC-SIMPLE_INCOMING-B-004
**Input:** cashFlowDirection=INCOMING, paymentPurpose=null
**Expected:** ruleName="SIMPLE_INCOMING", markupItems[0].taxBaseCode="1"

## Summary
| Type | Cases | Status |
|------|-------|--------|
| Positive | P1-P8 | ✅ All have expected |
| Negative | N1-N10 | ✅ All match SIMPLE_INCOMING (fallback catches all INCOMING) |
| Boundary | B1-B4 | ✅ |

## Notes
- SIMPLE_INCOMING is a fallback rule - it matches ANY INCOMING cash flow
- The N cases technically have INCOMING direction, so they match this fallback rule
- If a more specific rule matches (e.g., INCOMING_FROM_BUSINESS), that rule takes priority due to lower priority number