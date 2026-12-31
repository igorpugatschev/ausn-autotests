# CASH_DEPOSIT_4_9_2

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 66 |
| **Priority** | 4 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.9.2 |

## Condition (SpEl)
```
cashFlowDirection.name == 'INCOMING' and payer != null and payer.account != null and paymentPurpose != null and ( ( (payer.account.startsWith('30233') or payer.account.startsWith('30232')) and ( paymentPurpose.toLowerCase().contains('банкомат') or (paymentPurpose.toLowerCase().contains('наличн') and paymentPurpose.toLowerCase().contains('атм')) or (paymentPurpose.toLowerCase().contains('наличн') and paymentPurpose.toLowerCase().contains('atm')) ) and !( paymentPurpose.toLowerCase().contains('займ') or paymentPurpose.toLowerCase().contains('заем') or paymentPurpose.toLowerCase().contains('заём') or paymentPurpose.toLowerCase().contains('ссуд') or paymentPurpose.toLowerCase().contains('уставный капитал') or paymentPurpose.toLowerCase().contains('оплата за ') or paymentPurpose.toLowerCase().contains('по счету') or paymentPurpose.toLowerCase().contains('по счёту') or (paymentPurpose.toLowerCase().contains('счёт') and paymentPurpose.toLowerCase().contains('оплат')) or (paymentPurpose.toLowerCase().contains('счет') and paymentPurpose.toLowerCase().contains('оплат')) or paymentPurpose.toLowerCase().contains('оплата по дог') or paymentPurpose.toLowerCase().contains('платеж по дог') or paymentPurpose.toLowerCase().contains('аванс по дог') or paymentPurpose.toLowerCase().contains('аренд') or (paymentPurpose.toLowerCase().contains('оплат') and paymentPurpose.toLowerCase().contains('услуг')) or (paymentPurpose.toLowerCase().contains('оплат') and paymentPurpose.toLowerCase().contains('товар')) or (paymentPurpose.toLowerCase().contains('опл') and paymentPurpose.toLowerCase().contains('по сч')) or paymentPurpose.toLowerCase().contains('сч на оплату') or paymentPurpose.toLowerCase().contains('за услуг') or paymentPurpose.toLowerCase().contains('за товар') or (paymentPurpose.toLowerCase().contains('оплат') and paymentPurpose.toLowerCase().contains('работ')) ) ) or ( payer.account.startsWith('20202') and !paymentPurpose.containsAnyIgnoreCase('займ','заем','заём','ссуд') and !( paymentPurpose.containsAnyIgnoreCase('возврат', 'возвращ') and paymentPurpose.containsAnyIgnoreCase('подотчет', 'подотчёт', 'под отчет', 'под отчёт', 'командировочн', 'суточн') ) and !( (paymentPurpose.containsAnyIgnoreCase('вклад') or paymentPurpose.containsAnyIgnoreCase('взнос')) and paymentPurpose.containsAnyIgnoreCase('уставный капитал', 'уставной капитал', 'складочный капитал', 'добавочный капитал') ) and !( paymentPurpose.containsAnyIgnoreCase('вклад') and paymentPurpose.containsAnyIgnoreCase('в имущество') ) ) or ( (payer.account.startsWith('30233') or payer.account.startsWith('30232')) and (paymentPurpose.toLowerCase().contains('инкассация') or paymentPurpose.toLowerCase().contains('инкасация')) ) )
```

## Test Cases

### Positive: TC-CASH_DEPOSIT-P-001
**Input:** cashFlowDirection=INCOMING, payer.account="30233810800870003499", paymentPurpose="Внесение наличных через банкомат"
**Expected:** ruleName="CASH_DEPOSIT_4_9_2", markupItems[0].taxBaseCode="5"