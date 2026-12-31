# EXPENSE_REFUND_INCOMING_4_5_2

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 99 |
| **Priority** | 5 |
| **taxBaseCode** | 4 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.5.2 |

## Condition (SpEl)
```
cashFlowDirection.name == 'INCOMING' and payer != null and payer.account != null and (payer.account.startsWith('407') or payer.account.startsWith('408')) and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('возврат') and !(paymentPurpose.containsAnyIgnoreCase('займ','заем','заём','кредит','ссуд','договору цессии','договора цессии','подотчет','подотчёт','под отчет','под отчёт','безвозмездн','дарени','бескорыстн','залог','задаток','задатк','обеспечит','депозит','обеспечение по контракту','обеспечения по контракту','обеспечение контракта','обеспечения контракта','обеспечение договора','обеспечения договора','гарантийный взнос','гарантийного взнос','гарантийный платеж','гарантийного платеж') or paymentPurpose.containsAnyIgnoreCase('акт сверки','акта сверки','акту сверки') or paymentPurpose.containsAllIgnoreCase('финансов','помощ') or paymentPurpose.containsAllIgnoreCase('обеспечен','исполнени') or paymentPurpose.containsAllIgnoreCase('обеспечен','участи') or paymentPurpose.containsAllIgnoreCase('обеспечен','гарантийных обязательств') or paymentPurpose.containsAllIgnoreCase('гарантийных обязательств','контракт') or paymentPurpose.containsAllIgnoreCase('гарантийные обязательств','контракт'))
```

## Test Cases

### Positive: TC-EXPENSE_REFUND_INCOMING-P-001
**Input:** cashFlowDirection=INCOMING, payer.account="40702810000870003499", paymentPurpose="Возврат денежных средств за услуги"
**Expected:** ruleName="EXPENSE_REFUND_INCOMING_4_5_2", markupItems[0].taxBaseCode="4"

### Negative: TC-EXPENSE_REFUND_INCOMING-N-001
**Input:** cashFlowDirection=OUTGOING, payer.account="40702810000870003499", paymentPurpose="Возврат займа"
**Expected:** ruleName != "EXPENSE_REFUND_INCOMING_4_5_2"