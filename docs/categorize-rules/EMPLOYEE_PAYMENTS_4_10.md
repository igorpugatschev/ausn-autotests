# EMPLOYEE_PAYMENTS_4_10

## Metadata
| Field | Value |
|-------|-------|
| **DB ID** | 75 |
| **Priority** | 6 |
| **taxBaseCode** | 3 |
| **categoryCode** | null |
| **enabled** | true |
| **FNS Section** | 4.10 |

## Condition (SpEl)
```
cashFlowDirection.name == 'OUTGOING' and recipient != null and recipient.account != null and (recipient.account.startsWith('40817') or recipient.account.startsWith('40820') or recipient.account.startsWith('40702') or recipient.account.startsWith('30232') or recipient.account.startsWith('47422')) and paymentPurpose != null and (paymentPurpose.containsAnyIgnoreCase('зарплат','з/п','зп','оклад','прем','отпускн','больничн','salary','гпх','гпд','гражданско-правов','договор подряда','вознагражден','исполнител','contractor','remuneration','алим','з.п','зпл','по трудовому договору','отпуск','бонус') or (paymentPurpose.containsAnyIgnoreCase('аванс') and !(paymentPurpose.containsAnyIgnoreCase('оплата за','по счету','по счёту','по накл','счет-фактур','счёт-фактур','сч на оплату','за услуг','за товар','оплата по акту','оплата по дог','платеж по дог','платёж по дог','аванс по дог','аренд','за разработку') or paymentPurpose.containsAllIgnoreCase('счет','оплат') or paymentPurpose.containsAllIgnoreCase('счёт','оплат') or paymentPurpose.containsAllIgnoreCase('оплат','услуг') or paymentPurpose.containsAllIgnoreCase('оплат','товар') or paymentPurpose.containsAllIgnoreCase('оплат','накл') or paymentPurpose.containsAllIgnoreCase('оплат','упд') or paymentPurpose.containsAllIgnoreCase('оплат','работ') or paymentPurpose.containsAllIgnoreCase('транспортн','услуг') or paymentPurpose.containsAllIgnoreCase('опл','по сч') or paymentPurpose.containsAllIgnoreCase('опл','тн') or paymentPurpose.containsAllIgnoreCase('опл','с/ф') or paymentPurpose.containsAllIgnoreCase('опл','сф') or paymentPurpose.containsAllIgnoreCase('дог','подряд') or paymentPurpose.containsAllIgnoreCase('опл','сч-ф'))) or paymentPurpose.containsAllIgnoreCase('заработн','плат') or paymentPurpose.containsAllIgnoreCase('зар.','плат') or paymentPurpose.containsAllIgnoreCase('зараб.','плат') or paymentPurpose.containsAllIgnoreCase('оплат','труда','по дог') or paymentPurpose.containsAllIgnoreCase('лист','нетрудоспособ') or paymentPurpose.containsAllIgnoreCase('расчет','увольнени') or paymentPurpose.containsAllIgnoreCase('компенсаци','увольнени') or paymentPurpose.containsAllIgnoreCase('пособи','по уходу за ребенком'))
```

## Test Cases

### Positive: TC-EMPLOYEE_PAYMENTS-P-001
**Input:** cashFlowDirection=OUTGOING, recipient.account="40817810800870003498", paymentPurpose="Перечисление заработной платы за январь 2026"
**Expected:** ruleName="EMPLOYEE_PAYMENTS_4_10", markupItems[0].taxBaseCode="3"