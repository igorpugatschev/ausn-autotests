# BANK_COMMISSION_OUTGOING_4_7_1

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 65 |
| **Priority** | 9 |
| **taxBaseCode** | 3 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.7.1 |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and recipient != null and recipient.account != null and (recipient.account.startsWith('70601') or recipient.account.startsWith('47423') or recipient.account.startsWith('60309') or recipient.account.startsWith('60322') or recipient.account.startsWith('47502') or recipient.account.startsWith('60311') or recipient.account.startsWith('47443') or recipient.account.startsWith('47816') or recipient.account.startsWith('458')) and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('комис', 'тариф', 'фиксированная уступка', 'фикс. уступка', 'плат') and !paymentPurpose.containsAnyIgnoreCase('кредит', 'овердрафт')
```

## Test Cases

### Positive: TC-BANK_COMMISSION_OUTGOING-P-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="70601810000870003499", paymentPurpose="Комиссия за обслуживание"
**Expected:** ruleName="BANK_COMMISSION_OUTGOING_4_7_1", markupItems[0].taxBaseCode="3"

### Negative: TC-BANK_COMMISSION_OUTGOING-N-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="70601810000870003499", paymentPurpose="Кредитное пополнение"
**Expected:** ruleName != "BANK_COMMISSION_OUTGOING_4_7_1"