# ACQUIRING_INCOMING_4_4_1_FNS

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 62 |
| **Priority** | 1 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.4.1 |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING'
and paymentPurpose != null
and payer != null
and payer.account != null
and (
  (payer.account.startsWith('30232') or payer.account.startsWith('30233'))
  and (
    paymentPurpose.containsAnyIgnoreCase('экв', 'мерчант')
    or paymentPurpose.containsAllIgnoreCase('комис', 'терминал')
    or paymentPurpose.containsAllIgnoreCase('комис', 'эквайр')
    or paymentPurpose.containsAllIgnoreCase('терминал', 'эквайр')
    or paymentPurpose.contains('POS')
    or paymentPurpose.contains('эквайринг')
  )
)
```

## Test Cases

### Positive: TC-ACQUIRING_INCOMING-P-001
**Input:** cashFlowDirection=INCOMING, payer.account="30232810000870003499", paymentPurpose="Зачисление средств по терминалам эквайринга"
**Expected:** ruleName="ACQUIRING_INCOMING_4_4_1_FNS", markupItems[0].taxBaseCode="5"

### Positive: TC-ACQUIRING_INCOMING-P-002
**Input:** cashFlowDirection=INCOMING, payer.account="30232810000870003499", paymentPurpose="Оплата по договору мерчант комиссия банка 200 руб"
**Expected:** ruleName="ACQUIRING_INCOMING_4_4_1_FNS", markupItems[0].taxBaseCode="5"

### Positive: TC-ACQUIRING_INCOMING-P-003
**Input:** cashFlowDirection=INCOMING, payer.account="30232810000870003499", paymentPurpose="Возмещение средств по услуге эквайринга по реестру операций"
**Expected:** ruleName="ACQUIRING_INCOMING_4_4_1_FNS", markupItems[0].taxBaseCode="5"

### Positive: TC-ACQUIRING_INCOMING-P-004
**Input:** cashFlowDirection=INCOMING, payer.account="30232810000000001234", paymentPurpose="Перечисление по договору эквайринга №АЭ-12345 от 01.01.2025. Сумма комиссии: 1500.00 руб."
**Expected:** ruleName="ACQUIRING_INCOMING_4_4_1_FNS", markupItems[0].taxBaseCode="5"

### Negative: TC-ACQUIRING_INCOMING-N-001
**Input:** cashFlowDirection=OUTGOING, payer.account="30232810000870003499", paymentPurpose="Зачисление средств"
**Expected:** ruleName="FALLBACK_TO_DEFAULT" (OUTGOING direction)

### Negative: TC-ACQUIRING_INCOMING-N-002
**Input:** cashFlowDirection=INCOMING, payer.account="40722810000870003499", paymentPurpose="Зачисление средств по терминалам эквайринга"
**Expected:** ruleName="FALLBACK_TO_DEFAULT" (payer.account not 30232/30233)

### Negative: TC-ACQUIRING_INCOMING-N-005
**Input:** cashFlowDirection=INCOMING, payer=null, paymentPurpose="Перечисление по договору эквайринга"
**Expected:** ruleName="FALLBACK_TO_DEFAULT" (payer == null)

### Negative: TC-ACQUIRING_INCOMING-N-006
**Input:** cashFlowDirection=INCOMING, payer.account="40702810000000001234", paymentPurpose="Перечисление по договору эквайринга"
**Expected:** ruleName="FALLBACK_TO_DEFAULT" (payer.account not 30232/30233)

### Boundary: TC-ACQUIRING_INCOMING-B-001
**Input:** cashFlowDirection=INCOMING, payer.account="30232" (minimal prefix), paymentPurpose="Эквайринг зачисление"
**Expected:** ruleName="ACQUIRING_INCOMING_4_4_1_FNS", markupItems[0].taxBaseCode="5"

## Summary
| Type | Cases | Status |
|------|-------|--------|
| Positive | P1-P4 | ✅ |
| Negative | N1, N2, N5, N6 | ✅ |
| Boundary | B1 | ✅ |