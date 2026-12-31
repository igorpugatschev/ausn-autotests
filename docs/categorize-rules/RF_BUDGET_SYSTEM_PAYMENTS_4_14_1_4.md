# RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 11 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.14.1.4 |

## Condition (SpEL)
```
cashFlowDirection.name == 'OUTGOING' and recipient != null and recipient.account != null and recipient.account.startsWith('03') and kbk != null and kbk.substring(3, 6) == '116' and kbk != '39211607090060000140' and kbk != '39311607090070000140' and kbk != '39411607090080000140' and kbk != '39511607090090000140' and kbk.substring(0, 13) != '1821160516001' and kbk.substring(3, 10) != '1160701' and paymentPurpose != null and !paymentPurpose.toLowerCase().contains('контракт')
```

## Test Cases

### Positive: TC-RF_BUDGET_4-P-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="03900000000000045678", kbk="05011610000000000110", paymentPurpose="Прочий штраф в бюджет"
**Expected:** ruleName="RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4", markupItems[0].taxBaseCode="5"