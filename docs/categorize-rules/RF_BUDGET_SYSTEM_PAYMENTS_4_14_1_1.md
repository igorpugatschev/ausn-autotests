# RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_1

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 8 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.14.1.1 |

## Condition (SpEL)
```
cashFlowDirection.name == 'OUTGOING' and kbk != null and (kbk.substringAnyIgnoreCase(13, 17, '2100', '2200', '3000', '2110', '2210', '3010', '2011', '2211', '3011', '2013', '2213', '3013'))
```

## Test Cases

### Positive: TC-RF_BUDGET_1-P-001
**Input:** cashFlowDirection=OUTGOING, kbk="18211621000000000100", paymentPurpose="Уплата налога"
**Expected:** ruleName="RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_1", markupItems[0].taxBaseCode="5"