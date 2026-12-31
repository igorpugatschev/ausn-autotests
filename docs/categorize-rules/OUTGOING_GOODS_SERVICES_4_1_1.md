# OUTGOING_GOODS_SERVICES_4_1_1

## Метаданные

| Поле | Значение |
| --- | --- |
| DB ID | 60 |
| Приоритет | 7 |
| taxBaseCode | 3 |
| computation | amount |
| categoryCode | null |
| enabled | true |
| Раздел ФНС | 4.1.1 |

## Актуальный контракт

Правило применяется к исходящей операции между разными ИНН при наличии получателя и назначения платежа. Допустимые префиксы счёта получателя: `40502`, `40602`, а также сохранённые legacy-префиксы `407`, `40802`, `40807`, `40817`, `40820`, `40822`, `30111`.

Помимо существующих маркеров оплаты правило распознаёт пять комбинаций `containsAllIgnoreCase`:

- `опл` + `сог` + `дог`;
- `опл` + `заказ`;
- `опл` + `заявк`;
- `опл` + `сч`;
- `опл` + `дог`.

Из правила исключены назначения с `обеспечение по гк` и `обеспечения по гк`: при совпадении эти операции должны классифицироваться правилом `SECURITY_DEPOSIT_OUTGOING_4_18_3` с `taxBaseCode=5`, а не данным правилом.

Результат для данного правила: единственный `markupItem`, `taxBaseCode="3"`, `taxBaseAmount=amount`.

## Condition (SpEL)

```
cashFlowDirection.name == 'OUTGOING' and payer != null and recipient != null and payer.inn != null and recipient.inn != null and payer.inn != recipient.inn and recipient.account != null and (recipient.account.startsWith('40502') or recipient.account.startsWith('40602') or recipient.account.startsWith('407') or recipient.account.startsWith('40802') or recipient.account.startsWith('40807') or recipient.account.startsWith('40817') or recipient.account.startsWith('40820') or recipient.account.startsWith('40822') or recipient.account.startsWith('30111')) and paymentPurpose != null and (paymentPurpose.containsAnyIgnoreCase('оплата за','по счету','по счёту','по накл','счет-фактур','счёт-фактур','сч на оплату','за услуг','за товар','согласно счета','согласно счёта','оплата по акту','оплата по дог','платеж по дог','платёж по дог','аванс по дог','аренд','за разработку') or paymentPurpose.containsAllIgnoreCase('счет','оплат') or paymentPurpose.containsAllIgnoreCase('счёт','оплат') or paymentPurpose.containsAllIgnoreCase('оплат','услуг') or paymentPurpose.containsAllIgnoreCase('оплат','товар') or paymentPurpose.containsAllIgnoreCase('оплат','накл') or paymentPurpose.containsAllIgnoreCase('оплат','упд') or paymentPurpose.containsAllIgnoreCase('оплат','работ') or paymentPurpose.containsAllIgnoreCase('транспортн','услуг') or paymentPurpose.containsAllIgnoreCase('опл','по сч') or paymentPurpose.containsAllIgnoreCase('опл','тн') or paymentPurpose.containsAllIgnoreCase('опл','с/ф') or paymentPurpose.containsAllIgnoreCase('опл','сф') or paymentPurpose.containsAllIgnoreCase('дог','подряд') or paymentPurpose.containsAllIgnoreCase('опл','сч-ф') or paymentPurpose.containsAllIgnoreCase('опл','сог','дог') or paymentPurpose.containsAllIgnoreCase('опл','заказ') or paymentPurpose.containsAllIgnoreCase('опл','заявк') or paymentPurpose.containsAllIgnoreCase('опл','сч') or paymentPurpose.containsAllIgnoreCase('опл','дог')) and !paymentPurpose.containsAnyIgnoreCase('возвр','займ','заем','заём','ссуд','кредит','лизинг','на оплату налогов','заработн','залог','задаток','задатк','обеспечит','депозит','обеспечение по гк','обеспечения по гк','обеспечение по контракту','обеспечения по контракту','обеспечение контракта','обеспечения контракта','обеспечение договора','обеспечения договора','гарантийный взнос','гарантийного взнос','гарантийный платеж','гарантийного платеж') and !paymentPurpose.containsAllIgnoreCase('агентск','договор') and !paymentPurpose.containsAllIgnoreCase('обеспечен','исполнения') and !paymentPurpose.containsAllIgnoreCase('обеспечен','гарантийных обязательств') and !paymentPurpose.containsAllIgnoreCase('гарантийных обязательств','контракт') and !paymentPurpose.containsAllIgnoreCase('гарантийные обязательств','контракт')
```

## Источники

- Primary: GitLab MR !256, актуальный Liquibase XML, `categorizer.public.rules`.
- Traceability: Jira `PKAUSN-1799`.
- Secondary/conflict: общая страница Confluence устарела и не применяется для определения ожидаемого поведения.

## Автотесты

`tests/kafka/categorizer/test_outgoing_goods_services_4_1_1.py` использует единственный валидный шаблон `P1.json`; клиент создаёт уникальные идентификаторы операции перед каждой отправкой. Контрактная матрица покрывает новые префиксы, пять маркерных комбинаций, два legacy-префикса и два overlap-исключения. Near-miss матрица проверяет соседние префиксы `40501`/`40601` и отсутствие срабатывания для неполных наборов маркеров.
