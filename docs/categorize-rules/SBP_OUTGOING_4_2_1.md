# SBP_OUTGOING_4_2_1

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 63 |
| **Priority** | 2 |
| **taxBaseCode** | 3 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.2.1 |

## Condition (SpEL)
```
cashFlowDirection.name == 'OUTGOING' and paymentPurpose != null and recipient != null and recipient.account != null and recipient.account.startsWith('30232') and ((paymentPurpose.toLowerCase().contains('сбп') and (paymentPurpose.toLowerCase().contains('оплата за ') or paymentPurpose.toLowerCase().contains('по счету') or paymentPurpose.toLowerCase().contains('по счёту') or paymentPurpose.toLowerCase().contains('оплата по дог') or paymentPurpose.toLowerCase().contains('платеж по дог') or paymentPurpose.toLowerCase().contains('аванс по дог') or paymentPurpose.toLowerCase().contains('аренд') or paymentPurpose.toLowerCase().contains('счет-фактур') or paymentPurpose.toLowerCase().contains('счёт-фактур') or paymentPurpose.toLowerCase().contains('счёт') or paymentPurpose.toLowerCase().contains('счет') or paymentPurpose.toLowerCase().contains('сч на оплату') or paymentPurpose.toLowerCase().contains('за услуг') or paymentPurpose.toLowerCase().contains('за товар') or paymentPurpose.toLowerCase().contains('за разработку') or paymentPurpose.toLowerCase().contains('оплата по акту') or paymentPurpose.toLowerCase().contains('упд') or paymentPurpose.toLowerCase().contains('накл') or paymentPurpose.toLowerCase().contains('по накл') or paymentPurpose.toLowerCase().contains('работ'))) or (paymentPurpose.toLowerCase().contains('qr') and paymentPurpose.toLowerCase().contains('оплат'))) and not (paymentPurpose.toLowerCase().contains('между своими') or paymentPurpose.toLowerCase().contains('между счетами') or paymentPurpose.toLowerCase().contains('на собствен') or paymentPurpose.toLowerCase().contains('себе') or paymentPurpose.toLowerCase().contains('личные нужды') or paymentPurpose.toLowerCase().contains('личные средства') or paymentPurpose.toLowerCase().contains('займ') or paymentPurpose.toLowerCase().contains('заем') or paymentPurpose.toLowerCase().contains('заём') or paymentPurpose.toLowerCase().contains('возврат') or paymentPurpose.toLowerCase().contains('под отчет') or paymentPurpose.toLowerCase().contains('подотчет'))
```

## Test Cases

### Positive: TC-SBP_OUTGOING-P-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="30232810000870003499", paymentPurpose="Оплата за товар через СБП"
**Expected:** ruleName="SBP_OUTGOING_4_2_1", markupItems[0].taxBaseCode="3"

### Negative: TC-SBP_OUTGOING-N-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="40702810000870003499", paymentPurpose="Оплата за товар через СБП"
**Expected:** ruleName != "SBP_OUTGOING_4_2_1"