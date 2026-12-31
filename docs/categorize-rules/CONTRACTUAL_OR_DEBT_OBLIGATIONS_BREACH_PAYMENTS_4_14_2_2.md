# CONTRACTUAL_OR_DEBT_OBLIGATIONS_BREACH_PAYMENTS_4_14_2_2

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 13 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.14.2.2 |

## Condition (SpEL)
```
cashFlowDirection.name == 'OUTGOING' and kbk != null and (kbk.substring(3, 10) == '1160701' or ((kbk.substringAnyIgnoreCase(3, 13, '1160709001', '1160709002', '1160709004', '1160709005')) and paymentPurpose.toLowerCase().contains('контракт')) or (recipient != null and recipient.account != null and recipient.account.startsWith('03') and ((paymentPurpose.containsAllIgnoreCase('штраф', 'контракт')) or (paymentPurpose.containsAllIgnoreCase('штраф', 'договор')) or (paymentPurpose.containsAllIgnoreCase('неустойк', 'контракт')) or (paymentPurpose.containsAllIgnoreCase('неустойк', 'договор')) or (paymentPurpose.containsAllIgnoreCase('пени', 'по гк')) or (paymentPurpose.containsAllIgnoreCase('пеня', 'по гк')) or (paymentPurpose.containsAllIgnoreCase('штраф', 'по гк')) or (paymentPurpose.containsAllIgnoreCase('неустойк', 'по гк')))))
```

## Test Cases

### Positive: TC-CONTRACT_BREACH_2-P-001
**Input:** cashFlowDirection=OUTGOING, kbk="18211607010010000130", paymentPurpose="Штраф по государственному контракту"
**Expected:** ruleName="CONTRACTUAL_OR_DEBT_OBLIGATIONS_BREACH_PAYMENTS_4_14_2_2", markupItems[0].taxBaseCode="5"