# CONTRACTUAL_OR_DEBT_OBLIGATIONS_BREACH_PAYMENTS_4_14_2_1

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 12 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.14.2.1 |

## Condition (SpEL)
```
cashFlowDirection.name == 'OUTGOING' and recipient != null and recipient.account != null and (recipient.account.startsWith('407') or recipient.account.startsWith('408')) and paymentPurpose != null and (paymentPurpose.containsAnyIgnoreCase('штраф', 'пени', 'неустойк', 'санкци'))
```

## Test Cases

### Positive: TC-CONTRACT_BREACH_1-P-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="40702810000870003499", paymentPurpose="Штраф за нарушение договора"
**Expected:** ruleName="CONTRACTUAL_OR_DEBT_OBLIGATIONS_BREACH_PAYMENTS_4_14_2_1", markupItems[0].taxBaseCode="5"