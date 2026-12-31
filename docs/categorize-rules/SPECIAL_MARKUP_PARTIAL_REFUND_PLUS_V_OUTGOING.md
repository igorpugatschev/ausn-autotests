# SPECIAL_MARKUP_PARTIAL_REFUND_PLUS_V_OUTGOING

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 250 |
| **Priority** | 1 |
| **enabled** | true |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and paymentPurpose != null and @ruleExpressionFacade.hasSingleSpecialMarkupPartialRefundPlusVOutgoing(#this)
```

## Test Cases

### Positive: TC-SPECIAL_MARKUP_PARTIAL_REFUND_PLUS_V_OUTGOING-P-001
**Input:** cashFlowDirection=OUTGOING, paymentPurpose="Выплата +в+ части"
**Expected:** ruleName="SPECIAL_MARKUP_PARTIAL_REFUND_PLUS_V_OUTGOING"
