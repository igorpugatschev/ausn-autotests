# CORPORATE_CARD_PURCHASE_4_3_1

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 71 |
| **Priority** | 2 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.3.1 |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING'
and recipient != null
and recipient.account != null
and recipient.account.startsWith('30232')
and paymentPurpose != null
and (
  paymentPurpose.containsAnyIgnoreCase('покупка товара(терминал:', 'покупка товара (терминал:')
  or paymentPurpose.containsAnyIgnoreCase('отражение операции оплаты по карте')
  or (paymentPurpose.containsAllIgnoreCase('отражено по операции с картой', 'покупка'))
  or (paymentPurpose.containsAllIgnoreCase('расчеты через ту', 'по чеку', 'по карте'))
)
```

## Test Cases

### Positive: TC-CORPORATE_CARD_PURCHASE-P-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="30232900000000000045", paymentPurpose="Покупка товара(терминал: 12345)"
**Expected:** ruleName="CORPORATE_CARD_PURCHASE_4_3_1", markupItems[0].taxBaseCode="5"

### Positive: TC-CORPORATE_CARD_PURCHASE-P-002
**Input:** cashFlowDirection=OUTGOING, recipient.account="30232900000000000045", paymentPurpose="Отражение операции оплаты по карте"
**Expected:** ruleName="CORPORATE_CARD_PURCHASE_4_3_1", markupItems[0].taxBaseCode="5"

### Positive: TC-CORPORATE_CARD_PURCHASE-P-003
**Input:** cashFlowDirection=OUTGOING, recipient.account="30232900000000000045", paymentPurpose="Отражение операции с картой покупка по чеку"
**Expected:** ruleName="CORPORATE_CARD_PURCHASE_4_3_1", markupItems[0].taxBaseCode="5"

### Positive: TC-CORPORATE_CARD_PURCHASE-P-004
**Input:** cashFlowDirection=OUTGOING, recipient.account="30232810000000008888", paymentPurpose="Покупка товара(Терминал: T00123456). Карта **** 4321. Дата: 23.01.2026"
**Expected:** ruleName="CORPORATE_CARD_PURCHASE_4_3_1", markupItems[0].taxBaseCode="5"

### Positive: TC-CORPORATE_CARD_PURCHASE-P-006
**Input:** cashFlowDirection=OUTGOING, recipient.account="30232810000000008888", paymentPurpose="Покупка товара(Терминал: T00123456). Карта **** 4321. Дата: 23.01.2026"
**Expected:** ruleName="CORPORATE_CARD_PURCHASE_4_3_1", markupItems[0].taxBaseCode="5"

### Positive: TC-CORPORATE_CARD_PURCHASE-G-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="30232810000000008888", paymentPurpose="Покупка товара(Терминал: T00123456). Карта **** 4321. Дата: 23.01.2026"
**Expected:** ruleName="CORPORATE_CARD_PURCHASE_4_3_1", markupItems[0].taxBaseCode="5"

### Negative: TC-CORPORATE_CARD_PURCHASE-N-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="40722810000870003499" (not 30232), paymentPurpose="Покупка товара(терминал: 12345)"
**Expected:** ruleName="FALLBACK_TO_DEFAULT"

### Negative: TC-CORPORATE_CARD_PURCHASE-N-002
**Input:** cashFlowDirection=INCOMING, recipient.account="30232900000000000045", paymentPurpose="Покупка товара(терминал: 12345)"
**Expected:** ruleName="FALLBACK_TO_DEFAULT"

### Negative: TC-CORPORATE_CARD_PURCHASE-N-003
**Input:** cashFlowDirection=OUTGOING, recipient=null, paymentPurpose="Покупка товара(Терминал: T00123456)"
**Expected:** ruleName="FALLBACK_TO_DEFAULT"

### Negative: TC-CORPORATE_CARD_PURCHASE-N-005
**Input:** cashFlowDirection=OUTGOING, recipient.account="30232810000000008888", paymentPurpose="paymentPurpose == null" (string, not null)
**Expected:** ruleName depends on backend implementation

### Negative: TC-CORPORATE_CARD_PURCHASE-N-006
**Input:** cashFlowDirection=OUTGOING, recipient.account="30232810000000008888", paymentPurpose="Обычный перевод средств без маркеров"
**Expected:** ruleName="FALLBACK_TO_DEFAULT"

### Negative: TC-CORPORATE_CARD_PURCHASE-N-007
**Input:** cashFlowDirection=OUTGOING, recipient.account="30232810000000002222", paymentPurpose="Отражено по операции с картой №**** 4321 от 23.01.2026" (incomplete markers)
**Expected:** ruleName="FALLBACK_TO_DEFAULT"

### Boundary: TC-CORPORATE_CARD_PURCHASE-B-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="30232" (minimal prefix), paymentPurpose="Покупка товара (терминал: 1)"
**Expected:** ruleName="CORPORATE_CARD_PURCHASE_4_3_1", markupItems[0].taxBaseCode="5"

## Summary
| Type | Cases | Status |
|------|-------|--------|
| Positive | P1, P2, P3, P4, P6, G1 | ✅ |
| Negative | N1, N2, N3, N5, N6, N7 | ✅ |
| Boundary | B1 | ✅ |