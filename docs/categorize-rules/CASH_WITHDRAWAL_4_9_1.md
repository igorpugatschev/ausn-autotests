# CASH_WITHDRAWAL_4_9_1

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 74 |
| **Priority** | 4 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.9.1 |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and paymentPurpose != null and (paymentPurpose.containsAnyIgnoreCase('выдача наличных денег в банкомате', 'снятие по карте ч-з ту', 'выдача наличных в атм', 'выдача наличных по банковским картам', 'отражение операции снятия наличных в атм') or (paymentPurpose.containsAllIgnoreCase('отражено по операции', 'с карт', 'выдача наличных'))) and (recipient.account.startsWith('20202') or (paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('выдача наличных денег в банкомате', 'снятие по карте ч-з ту', 'выдача наличных в атм', 'выдача наличных по банковским картам', 'отражение операции снятия наличных в атм', 'выдача наличных денежных средств по карте банка в то банка')))
```

## Test Cases

### Positive: TC-CASH_WITHDRAWAL-P-001
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Выдача наличных денег в банкомате", recipient.account="20202810000870003499"
**Expected:** ruleName="CASH_WITHDRAWAL_4_9_1", markupItems[0].taxBaseCode="5"