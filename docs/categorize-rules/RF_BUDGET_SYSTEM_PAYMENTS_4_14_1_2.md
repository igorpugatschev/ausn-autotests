# RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_2

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 9 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.14.1.2 |

## Condition (SpEL)
```
cashFlowDirection.name == 'OUTGOING' and kbk != null and kbk.substring(0, 13) == '1821160516001' and kbk.substring(17, 20) == '140' and (kbk.substring(13, 17) == '9000' or kbk.substringIntInRange(13, 17, 1, 21))
```

## Test Cases

### Positive: TC-RF_BUDGET_2-P-001
**Input:** cashFlowDirection=OUTGOING, kbk="18211605160010000140", paymentPurpose="Штраф по налоговому нарушению"
**Expected:** ruleName="RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_2", markupItems[0].taxBaseCode="5"