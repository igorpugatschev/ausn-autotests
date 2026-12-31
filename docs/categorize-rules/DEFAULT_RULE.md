# DEFAULT_RULE

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 1 |
| **Priority** | 20 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | Catch-all |

## Condition (SpEL)
```
true
```

## Test Cases

### Positive: TC-DEFAULT_RULE-P-001
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Некая операция"
**Expected:** ruleName="DEFAULT_RULE", markupItems[0].taxBaseCode="5"

### Positive: TC-DEFAULT_RULE-P-002
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Некая операция"
**Expected:** ruleName="DEFAULT_RULE", markupItems[0].taxBaseCode="5"