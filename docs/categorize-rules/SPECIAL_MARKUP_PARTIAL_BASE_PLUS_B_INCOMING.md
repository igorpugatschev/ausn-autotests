# SPECIAL_MARKUP_PARTIAL_BASE_PLUS_B_INCOMING

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 238 |
| **Priority** | 1 |
| **enabled** | true |

## Condition (SpEl)
```
cashFlowDirection.name == 'INCOMING' and paymentPurpose != null and @ruleExpressionFacade.hasSpecialMarkupPartialBasePlusBIncoming(#this)
```

## Test Cases

### Positive: TC-SPECIAL_MARKUP_PARTIAL_BASE_PLUS_B_INCOMING-P-001
**Input:** cashFlowDirection=INCOMING, paymentPurpose="Частичное поступление +б+"
**Expected:** ruleName="SPECIAL_MARKUP_PARTIAL_BASE_PLUS_B_INCOMING"
