# SPECIAL_MARKUP_PARTIAL_BASE_PLUS_B_OUTGOING

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 235 |
| **Priority** | 1 |
| **enabled** | true |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and paymentPurpose != null and @ruleExpressionFacade.hasSingleSpecialMarkupPartialBasePlusB(#this)
```

## Test Cases

### Positive: TC-SPECIAL_MARKUP_PARTIAL_BASE_PLUS_B_OUTGOING-P-001
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Частичный платеж +б+"
**Expected:** ruleName="SPECIAL_MARKUP_PARTIAL_BASE_PLUS_B_OUTGOING"
