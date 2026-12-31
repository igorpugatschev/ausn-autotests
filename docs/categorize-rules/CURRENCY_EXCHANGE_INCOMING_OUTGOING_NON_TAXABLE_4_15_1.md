# CURRENCY_EXCHANGE_INCOMING_OUTGOING_NON_TAXABLE_4_15_1

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 107 |
| **Priority** | 2 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.15.1 |

## Condition (SpEL)
```
(cashFlowDirection.name == 'INCOMING' or cashFlowDirection.name == 'OUTGOING') and payer != null and recipient != null and payer.inn != null and recipient.inn != null and payer.inn == recipient.inn and paymentPurpose != null and paymentPurpose.containsAllIgnoreCase('исполнена заявка', 'клиента', 'по курсу')
```

## Test Cases

### Positive: TC-CURRENCY_EXCHANGE-P-001
**Input:** cashFlowDirection=INCOMING, payer.inn=recipient.inn, paymentPurpose="Исполнена заявка клиента на покупку валюты по курсу 75.50"
**Expected:** ruleName="CURRENCY_EXCHANGE_INCOMING_OUTGOING_NON_TAXABLE_4_15_1", markupItems[0].taxBaseCode="5"