# BROKER_BOND_INTEREST_INCOMING_4_23_6

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 113 |
| **Priority** | 7 |
| **taxBaseCode** | 1 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.23.6 |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING' and payer != null and payer.account != null and (payer.account.startsWith('30601') or payer.account.startsWith('30606')) and paymentPurpose != null and paymentPurpose.toLowerCase().contains('брокерск') and (paymentPurpose.toLowerCase().contains('вывод') or paymentPurpose.toLowerCase().contains('перевод') or paymentPurpose.toLowerCase().contains('перечислен'))
```

## Test Cases

### Positive: TC-BROKER_BOND_INTEREST_INCOMING_4_23_6-P-001
**Input:** cashFlowDirection=INCOMING, payer.account="30601810000000001234", paymentPurpose="Брокерский вывод средств"
**Expected:** ruleName="BROKER_BOND_INTEREST_INCOMING_4_23_6", markupItems[0].taxBaseCode="1"

### Positive: TC-BROKER_BOND_INTEREST_INCOMING_4_23_6-P-002
**Input:** cashFlowDirection=INCOMING, payer.account="30606810000000001234", paymentPurpose="Брокерское перечисление процентов"
**Expected:** ruleName="BROKER_BOND_INTEREST_INCOMING_4_23_6", markupItems[0].taxBaseCode="1"

### Negative: TC-BROKER_BOND_INTEREST_INCOMING_4_23_6-N-001
**Input:** cashFlowDirection=INCOMING, payer.account="30601810000000001234", paymentPurpose="Брокерская комиссия"
**Expected:** rule not matched (no вывод/перевод/перечислен)