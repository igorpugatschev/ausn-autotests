# ISSUING_ADVANCE_TO_EMPLOYEE_4_16_1

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 81 |
| **Priority** | 4 |
| **taxBaseCode** | 5 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.16.1 |

## Condition (SpEL)
```
cashFlowDirection.name == 'OUTGOING' and payer != null and payer.inn != null and recipient != null and recipient.account != null and recipient.inn != null and (recipient.account.startsWith('30232') or recipient.account.startsWith('40817') or recipient.account.startsWith('40820')) and paymentPurpose != null and (paymentPurpose.containsAnyIgnoreCase('под отчет','подотчет','под отчёт','подотчёт','командировочн','суточн','аванс отч') or paymentPurpose.containsAllIgnoreCase('хоз','нужд') or paymentPurpose.containsAllIgnoreCase('хоз','расход') or paymentPurpose.containsAllIgnoreCase('авансов','отчет') or paymentPurpose.containsAllIgnoreCase('авансов','отчёт')) and payer.inn != recipient.inn
```

## Test Cases

### Positive: TC-ADVANCE_TO_EMPLOYEE-P-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="30232810800870003499", paymentPurpose="Выдача под отчет на командировочные расходы"
**Expected:** ruleName="ISSUING_ADVANCE_TO_EMPLOYEE_4_16_1", markupItems[0].taxBaseCode="5"