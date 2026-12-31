# LOAN_INCOMING_4_11_4

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 103 |
| **Priority** | 5 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.11.4 |

## Condition (SpEl)
```
cashFlowDirection.name == 'INCOMING' and payer != null and payer.account != null and (payer.account.startsWith('407') or payer.account.startsWith('408') or payer.account.startsWith('30232') or payer.account.startsWith('30233') or payer.account.startsWith('20202')) and paymentPurpose != null and (paymentPurpose.containsAnyIgnoreCase('займ') or paymentPurpose.containsAnyIgnoreCase('заем') or paymentPurpose.containsAnyIgnoreCase('заём') or paymentPurpose.containsAnyIgnoreCase('ссуд')) and !paymentPurpose.containsAnyIgnoreCase('возврат','расчет','погашени','платеж по договору') and !paymentPurpose.containsAnyIgnoreCase('проценты','процентов','перечисление %','выплата %','оплата %','уплата %') and !((payer.account.startsWith('407') or payer.account.startsWith('408') or payer.account.startsWith('30232') or payer.account.startsWith('30233')) and (paymentPurpose.containsAnyIgnoreCase('процент') or paymentPurpose.containsAnyIgnoreCase('%'))) and !((paymentPurpose.containsAnyIgnoreCase('процент') and paymentPurpose.containsAnyIgnoreCase('за пользование денежными средствами')) or (paymentPurpose.containsAnyIgnoreCase('%') and paymentPurpose.containsAnyIgnoreCase('за пользование денежными средствами')))
```

## Test Cases

### Positive: TC-LOAN_INCOMING-P-001
**Input:** cashFlowDirection=INCOMING, payer.account="40702810000870003499", paymentPurpose="Получение займа от контрагента"
**Expected:** ruleName="LOAN_INCOMING_4_11_4", markupItems[0].taxBaseCode="5"