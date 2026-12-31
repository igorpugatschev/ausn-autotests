# RETURN_ADVANCE_FROM_EMPLOYEE_4_16_2

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 82 |
| **Priority** | 3 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.16.2 |

## Condition (SpEL)
```
cashFlowDirection.name == 'INCOMING' and payer != null and payer.account != null and (payer.account.startsWith('30232') or payer.account.startsWith('40817') or payer.account.startsWith('40820') or payer.account.startsWith('20202')) and paymentPurpose != null and paymentPurpose.containsAnyIgnoreCase('возврат', 'возвращ') and paymentPurpose.containsAnyIgnoreCase('подотчет', 'подотчёт', 'под отчёт', 'под отчет', 'командировочн', 'суточн') and payer.inn != recipient.inn
```

## Test Cases

### Positive: TC-RETURN_ADVANCE-P-001
**Input:** cashFlowDirection=INCOMING, payer.account="30232810800870003499", paymentPurpose="Возврат подотчетных средств за командировку"
**Expected:** ruleName="RETURN_ADVANCE_FROM_EMPLOYEE_4_16_2", markupItems[0].taxBaseCode="5"