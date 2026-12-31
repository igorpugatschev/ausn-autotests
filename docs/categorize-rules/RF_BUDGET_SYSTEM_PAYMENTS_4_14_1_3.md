# RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_3

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 10 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.14.1.3 |

## Condition (SpEL)
```
cashFlowDirection.name == 'OUTGOING' and kbk != null and (kbk == '39211607090060000140' or kbk == '39311607090070000140' or kbk == '39411607090080000140' or kbk == '39511607090090000140')
```

## Test Cases

### Positive: TC-RF_BUDGET_3-P-001
**Input:** cashFlowDirection=OUTGOING, kbk="39211607090060000140", paymentPurpose="Штраф в ПФР"
**Expected:** ruleName="RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_3", markupItems[0].taxBaseCode="5"