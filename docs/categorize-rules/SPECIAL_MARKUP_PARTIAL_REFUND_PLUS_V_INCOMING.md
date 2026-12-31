# SPECIAL_MARKUP_PARTIAL_REFUND_PLUS_V_INCOMING

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 249 |
| **Priority** | 1 |
| **enabled** | true |

## Condition (SpEl)
```
cashFlowDirection.name == 'INCOMING' and paymentPurpose != null and @ruleExpressionFacade.hasValidSpecialMarkupPartialRefundPlusV(#this)
```

## Test Cases

### Positive: TC-SPECIAL_MARKUP_PARTIAL_REFUND_PLUS_V_INCOMING-P-001
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Возврат +в+ частичный"
**Expected:** ruleName="SPECIAL_MARKUP_PARTIAL_REFUND_PLUS_V_INCOMING"
