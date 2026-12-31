# OUTGOING_FREE_TRANSFER_4_20_1

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 98 |
| **Priority** | 6 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.20.1 |

## Condition (SpEL)
```
cashFlowDirection.name == 'OUTGOING' and paymentPurpose != null and ( paymentPurpose.containsAnyIgnoreCase('безвозмездн','дарение','дарен','помощь учредителя','помощь от учредителя','помощи учредителя','помощи от учредителя','финансовая помощь','финансовой помощи','бескорыстн') or paymentPurpose.containsAllIgnoreCase('благотворительн','взнос') or paymentPurpose.containsAllIgnoreCase('благотворительн','пожертвовани') or paymentPurpose.containsAllIgnoreCase('благотворительн','платеж') or paymentPurpose.containsAllIgnoreCase('благотворительн','помощь') or paymentPurpose.containsAllIgnoreCase('благотворительн','цели') ) and !paymentPurpose.containsAnyIgnoreCase('возврат','комис')
```

## Test Cases

### Positive: TC-OUTGOING_FREE_TRANSFER_4_20_1-P-001
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Безвозмездная передача денежных средств"
**Expected:** ruleName="OUTGOING_FREE_TRANSFER_4_20_1", markupItems[0].taxBaseCode="5"

### Positive: TC-OUTGOING_FREE_TRANSFER_4_20_1-P-002
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Дарение сотруднику"
**Expected:** ruleName="OUTGOING_FREE_TRANSFER_4_20_1", markupItems[0].taxBaseCode="5"

### Positive: TC-OUTGOING_FREE_TRANSFER_4_20_1-P-003
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Благотворительный взнос на цели"
**Expected:** ruleName="OUTGOING_FREE_TRANSFER_4_20_1", markupItems[0].taxBaseCode="5"

### Negative: TC-OUTGOING_FREE_TRANSFER_4_20_1-N-001
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Возврат безвозмездной передачи"
**Expected:** rule not matched (contains 'возврат')

### Negative: TC-OUTGOING_FREE_TRANSFER_4_20_1-N-002
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Безвозмездное поступление"
**Expected:** rule not matched (INCOMING direction)