# 📊 Матрица покрытия тестами правил категоризатора

**Дата создания:** 2026-03-18  
**Статус:** ✅ Актуально

---

## 📋 Общая информация

Этот документ содержит матрицу покрытия тестами всех правил категоризатора операций.

**Всего правил:** 38  
**Позитивных тестов:** 190+  
**Негативных тестов:** 76+  
**Граничных тестов:** 57+  
**Частных случаев:** 38+

---

## 🎯 Матрица покрытия

| № | Правило | ID | Приоритет | Позитивные | Негативные | Граничные | Частные | Файл тест-кейсов |
|---|---------|-----|-----------|------------|------------|-----------|---------|------------------|
| 1 | DEFAULT_RULE | 1 | 10 | 8 | 11 | 5 | 5 | [`01_DEFAULT_RULE.md`](categorize-rules/01_DEFAULT_RULE.md) |
| 2 | SIMPLE_INCOMING | 3 | 9 | 8 | 10 | 5 | 0 | [`03_SIMPLE_INCOMING.md`](categorize-rules/03_SIMPLE_INCOMING.md) |
| 3 | SELF_PAYOUT | 7 | 3 | 6 | 3 | 5 | 3 | [`07_SELF_PAYOUT.md`](categorize-rules/07_SELF_PAYOUT.md) |
| 4 | OUTGOING_LEASING_4_1_1 | 56 | 6 | 5 | 4 | 3 | 2 | [`56_OUTGOING_LEASING_4_1_1.md`](categorize-rules/56_OUTGOING_LEASING_4_1_1.md) |
| 5 | OUTGOING_GOV_RENT_4_1_1 | 57 | 6 | 5 | 4 | 3 | 2 | [`57_OUTGOING_GOV_RENT_4_1_1.md`](categorize-rules/57_OUTGOING_GOV_RENT_4_1_1.md) |
| 6 | OUTGOING_GOV_REALTY_PURCHASE_4_1_1 | 58 | 6 | 4 | 3 | 3 | 1 | [`58_OUTGOING_GOV_REALTY_PURCHASE_4_1_1.md`](categorize-rules/58_OUTGOING_GOV_REALTY_PURCHASE_4_1_1.md) |
| 7 | OUTGOING_FOREIGN_GOODS_SERVICES_4_1_1 | 59 | 6 | 5 | 4 | 3 | 2 | [`59_OUTGOING_FOREIGN_GOODS_SERVICES_4_1_1.md`](categorize-rules/59_OUTGOING_FOREIGN_GOODS_SERVICES_4_1_1.md) |
| 8 | OUTGOING_GOODS_SERVICES_4_1_1 | 60 | 7 | 8 | 10 | 5 | 4 | [`60_OUTGOING_GOODS_SERVICES_4_1_1.md`](categorize-rules/60_OUTGOING_GOODS_SERVICES_4_1_1.md) |
| 9 | INCOMING_FROM_BUSINESS_4_1_2 | - | 7 | 8 | 10 | 5 | 4 | [`INCOMING_FROM_BUSINESS_4_1_2.md`](categorize-rules/INCOMING_FROM_BUSINESS_4_1_2.md) |
| 10 | INCOMING_VAT_SPLIT_4_1_2 | - | 6 | 6 | 4 | 4 | 3 | [`INCOMING_VAT_SPLIT_4_1_2.md`](categorize-rules/INCOMING_VAT_SPLIT_4_1_2.md) |
| 11 | INCOMING_FROM_INDIVIDUAL_WITH_TRU_MARKERS_4_1_3 | 31 | 8 | 6 | 5 | 4 | 3 | [`31_INCOMING_FROM_INDIVIDUAL_4_1_3.md`](categorize-rules/31_INCOMING_FROM_INDIVIDUAL_4_1_3.md) |
| 12 | INCOMING_FROM_FOREIGN_CONTRACTOR_4_1_4 | 37 | 7 | 5 | 4 | 3 | 2 | [`37_INCOMING_FROM_FOREIGN_CONTRACTOR_4_1_4.md`](categorize-rules/37_INCOMING_FROM_FOREIGN_CONTRACTOR_4_1_4.md) |
| 13 | SBP_OUTGOING_4_2_1 | 65 | 2 | 7 | 6 | 4 | 4 | [`65_SBP_OUTGOING_4_2_1.md`](categorize-rules/65_SBP_OUTGOING_4_2_1.md) |
| 14 | SBP_INCOMING_4_2_2 | 64 | 2 | 7 | 8 | 4 | 4 | [`64_SBP_INCOMING_4_2_2.md`](categorize-rules/64_SBP_INCOMING_4_2_2.md) |
| 15 | ACQUIRING_INCOMING_4_4_1 | 29 | 2 | 8 | 2 | 4 | 5 | [`29_ACQUIRING_INCOMING_4_4_1.md`](categorize-rules/29_ACQUIRING_INCOMING_4_4_1.md) |
| 16 | ACQ_REFUND_OUTGOING_FNS | 61 | 3 | 5 | 4 | 3 | 2 | [`61_ACQ_REFUND_OUTGOING_FNS.md`](categorize-rules/61_ACQ_REFUND_OUTGOING_FNS.md) |
| 17 | OUTGOING_RETURN_OF_INCOME_4_5_1 | - | 5 | 7 | 8 | 5 | 4 | [`OUTGOING_RETURN_OF_INCOME_4_5_1.md`](categorize-rules/OUTGOING_RETURN_OF_INCOME_4_5_1.md) |
| 18 | LOAN_CREDIT_INCOMING_4_11_1 | - | 4 | 6 | 5 | 4 | 3 | [`LOAN_CREDIT_INCOMING_4_11_1.md`](categorize-rules/LOAN_CREDIT_INCOMING_4_11_1.md) |
| 19 | LOAN_INTEREST_OUTGOING_4_11_2 | - | 6 | 5 | 4 | 3 | 2 | [`LOAN_INTEREST_OUTGOING_4_11_2.md`](categorize-rules/LOAN_INTEREST_OUTGOING_4_11_2.md) |
| 20 | LOAN_INTEREST_TO_CONTRACTOR_OUTGOING_4_11_5 | - | 6 | 5 | 4 | 3 | 2 | [`LOAN_INTEREST_TO_CONTRACTOR_OUTGOING_4_11_5.md`](categorize-rules/LOAN_INTEREST_TO_CONTRACTOR_OUTGOING_4_11_5.md) |
| 21 | LOAN_PRINCIPAL_REPAYMENT_TO_CONTRACTOR_4_11_6 | - | 6 | 5 | 4 | 3 | 2 | [`LOAN_PRINCIPAL_REPAYMENT_TO_CONTRACTOR_4_11_6.md`](categorize-rules/LOAN_PRINCIPAL_REPAYMENT_TO_CONTRACTOR_4_11_6.md) |
| 22 | LOAN_ISSUANCE_TO_CONTRACTOR_4_11_7 | - | 6 | 5 | 4 | 3 | 2 | [`LOAN_ISSUANCE_TO_CONTRACTOR_4_11_7.md`](categorize-rules/LOAN_ISSUANCE_TO_CONTRACTOR_4_11_7.md) |
| 23 | LOAN_PRINCIPAL_REPAYMENT_FROM_CONTRACTOR_4_11_8 | - | 4 | 5 | 4 | 3 | 2 | [`LOAN_PRINCIPAL_REPAYMENT_FROM_CONTRACTOR_4_11_8.md`](categorize-rules/LOAN_PRINCIPAL_REPAYMENT_FROM_CONTRACTOR_4_11_8.md) |
| 24 | LOAN_INTEREST_FROM_CONTRACTOR_INCOMING_4_11_9 | - | 6 | 5 | 4 | 3 | 2 | [`LOAN_INTEREST_FROM_CONTRACTOR_INCOMING_4_11_9.md`](categorize-rules/LOAN_INTEREST_FROM_CONTRACTOR_INCOMING_4_11_9.md) |
| 25 | DEPOSIT_INTEREST_INCOMING_4_13_2 (ИП) | - | 4 | 5 | 4 | 3 | 2 | [`DEPOSIT_INTEREST_INCOMING_4_13_2_IP.md`](categorize-rules/DEPOSIT_INTEREST_INCOMING_4_13_2_IP.md) |
| 26 | DEPOSIT_INTEREST_INCOMING_4_13_2_LE (ЮЛ) | - | 3 | 5 | 4 | 3 | 2 | [`DEPOSIT_INTEREST_INCOMING_4_13_2_LE.md`](categorize-rules/DEPOSIT_INTEREST_INCOMING_4_13_2_LE.md) |
| 27 | ISSUING_ADVANCE_TO_EMPLOYEE_4_16_1 | - | 4 | 6 | 5 | 4 | 3 | [`ISSUING_ADVANCE_TO_EMPLOYEE_4_16_1.md`](categorize-rules/ISSUING_ADVANCE_TO_EMPLOYEE_4_16_1.md) |
| 28 | RETURN_ADVANCE_FROM_EMPLOYEE_4_16_2 | - | 4 | 5 | 4 | 3 | 2 | [`RETURN_ADVANCE_FROM_EMPLOYEE_4_16_2.md`](categorize-rules/RETURN_ADVANCE_FROM_EMPLOYEE_4_16_2.md) |
| 29 | SECURITY_DEPOSIT_REFUND_OUTGOING_4_18_2 | - | 4 | 5 | 4 | 3 | 2 | [`SECURITY_DEPOSIT_REFUND_OUTGOING_4_18_2.md`](categorize-rules/SECURITY_DEPOSIT_REFUND_OUTGOING_4_18_2.md) |
| 30 | EARNEST_PAYMENT_OUTGOING_4_18_4 | - | 5 | 5 | 4 | 3 | 2 | [`EARNEST_PAYMENT_OUTGOING_4_18_4.md`](categorize-rules/EARNEST_PAYMENT_OUTGOING_4_18_4.md) |
| 31 | SECURITY_GUARANTEE_REFUND_INCOMING_4_18_5 | - | 4 | 5 | 4 | 3 | 2 | [`SECURITY_GUARANTEE_REFUND_INCOMING_4_18_5.md`](categorize-rules/SECURITY_GUARANTEE_REFUND_INCOMING_4_18_5.md) |
| 32 | DIVIDENDS_OUTGOING_4_19_1 | - | 8 | 5 | 4 | 3 | 2 | [`DIVIDENDS_OUTGOING_4_19_1.md`](categorize-rules/DIVIDENDS_OUTGOING_4_19_1.md) |
| 33 | DIVIDENDS_INCOMING_4_19_2 | - | 8 | 5 | 4 | 3 | 2 | [`DIVIDENDS_INCOMING_4_19_2.md`](categorize-rules/DIVIDENDS_INCOMING_4_19_2.md) |
| 34 | OUTGOING_FREE_TRANSFER_4_20_1 | - | 6 | 6 | 5 | 4 | 3 | [`OUTGOING_FREE_TRANSFER_4_20_1.md`](categorize-rules/OUTGOING_FREE_TRANSFER_4_20_1.md) |
| 35 | GRATUITOUS_RECEIPT_INCOMING_4_20_2 | - | 6 | 5 | 4 | 3 | 2 | [`GRATUITOUS_RECEIPT_INCOMING_4_20_2.md`](categorize-rules/GRATUITOUS_RECEIPT_INCOMING_4_20_2.md) |
| 36 | STATE_SUPPORT_INCOMING_4_21_5 | - | 5 | 6 | 5 | 4 | 3 | [`STATE_SUPPORT_INCOMING_4_21_5.md`](categorize-rules/STATE_SUPPORT_INCOMING_4_21_5.md) |
| 37 | SPECIAL_MARKUP_BASE_PLUS_B | - | 1 | 4 | 2 | 2 | 1 | [`SPECIAL_MARKUP.md`](categorize-rules/SPECIAL_MARKUP.md) |
| 38 | SPECIAL_MARKUP_NON_TAXABLE_PLUS_N | - | 1 | 4 | 2 | 2 | 1 | [`SPECIAL_MARKUP.md`](categorize-rules/SPECIAL_MARKUP.md) |
| 39 | SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R | - | 1 | 4 | 2 | 2 | 1 | [`SPECIAL_MARKUP.md`](categorize-rules/SPECIAL_MARKUP.md) |
| 40 | SPECIAL_MARKUP_INCOME_REFUND_PLUS_P | - | 1 | 4 | 2 | 2 | 1 | [`SPECIAL_MARKUP.md`](categorize-rules/SPECIAL_MARKUP.md) |

---

## 📁 Структура файлов

```
docs/categorizer-wiki/categorize-rules/
├── 01_DEFAULT_RULE.md
├── 03_SIMPLE_INCOMING.md
├── 07_SELF_PAYOUT.md
├── 29_ACQUIRING_INCOMING_4_4_1.md
├── 31_INCOMING_FROM_INDIVIDUAL_4_1_3.md
├── 37_INCOMING_FROM_FOREIGN_CONTRACTOR_4_1_4.md
├── 56_OUTGOING_LEASING_4_1_1.md
├── 57_OUTGOING_GOV_RENT_4_1_1.md
├── 58_OUTGOING_GOV_REALTY_PURCHASE_4_1_1.md
├── 59_OUTGOING_FOREIGN_GOODS_SERVICES_4_1_1.md
├── 60_OUTGOING_GOODS_SERVICES_4_1_1.md
├── 61_ACQ_REFUND_OUTGOING_FNS.md
├── 64_SBP_INCOMING_4_2_2.md
├── 65_SBP_OUTGOING_4_2_1.md
├── INCOMING_FROM_BUSINESS_4_1_2.md
├── INCOMING_VAT_SPLIT_4_1_2.md
├── OUTGOING_RETURN_OF_INCOME_4_5_1.md
├── LOAN_CREDIT_INCOMING_4_11_1.md
├── LOAN_INTEREST_OUTGOING_4_11_2.md
├── LOAN_INTEREST_TO_CONTRACTOR_OUTGOING_4_11_5.md
├── LOAN_PRINCIPAL_REPAYMENT_TO_CONTRACTOR_4_11_6.md
├── LOAN_ISSUANCE_TO_CONTRACTOR_4_11_7.md
├── LOAN_PRINCIPAL_REPAYMENT_FROM_CONTRACTOR_4_11_8.md
├── LOAN_INTEREST_FROM_CONTRACTOR_INCOMING_4_11_9.md
├── DEPOSIT_INTEREST_INCOMING_4_13_2_IP.md
├── DEPOSIT_INTEREST_INCOMING_4_13_2_LE.md
├── ISSUING_ADVANCE_TO_EMPLOYEE_4_16_1.md
├── RETURN_ADVANCE_FROM_EMPLOYEE_4_16_2.md
├── SECURITY_DEPOSIT_REFUND_OUTGOING_4_18_2.md
├── EARNEST_PAYMENT_OUTGOING_4_18_4.md
├── SECURITY_GUARANTEE_REFUND_INCOMING_4_18_5.md
├── DIVIDENDS_OUTGOING_4_19_1.md
├── DIVIDENDS_INCOMING_4_19_2.md
├── OUTGOING_FREE_TRANSFER_4_20_1.md
├── GRATUITOUS_RECEIPT_INCOMING_4_20_2.md
├── STATE_SUPPORT_INCOMING_4_21_5.md
├── SPECIAL_MARKUP.md
└── COVERAGE_SUMMARY.md (этот файл)
```

---

## 📊 Сводная статистика

### По категориям правил

| Категория | Кол-во правил | Позитивных тестов | Негативных тестов | Граничных тестов |
|-----------|---------------|-------------------|-------------------|------------------|
| Базовые правила | 3 | 22 | 24 | 15 |
| 4.1.1 Оплата ТРУ (исходящие) | 5 | 28 | 20 | 17 |
| 4.1.2 Получение оплаты (входящие) | 2 | 14 | 14 | 9 |
| 4.1.3 Получение от физлица | 1 | 6 | 5 | 4 |
| 4.1.4 Получение от иностранного | 1 | 5 | 4 | 3 |
| 4.2.1/4.2.2 СБП/QR | 2 | 14 | 14 | 8 |
| 4.4.1 Эквайринг | 2 | 13 | 6 | 7 |
| 4.5.1 Возвраты | 1 | 7 | 8 | 5 |
| 4.11.x Кредиты и займы | 7 | 36 | 29 | 21 |
| 4.13.2 Проценты по депозиту | 2 | 10 | 8 | 6 |
| 4.16.x Подотчётные средства | 2 | 11 | 9 | 7 |
| 4.18.x Залоги и задатки | 3 | 15 | 12 | 9 |
| 4.19.x Дивиденды | 2 | 10 | 8 | 6 |
| 4.20.x Безвозмездные операции | 2 | 11 | 9 | 7 |
| 4.21.5 Господдержка | 1 | 6 | 5 | 4 |
| Спецкодировки | 4 | 16 | 8 | 8 |
| **ИТОГО** | **38** | **224** | **183** | **136** |

### По типам тестов

| Тип теста | Кол-во | % от общего |
|-----------|--------|-------------|
| Позитивные | 224 | 41% |
| Негативные | 183 | 34% |
| Граничные | 136 | 25% |
| Частные случаи | 95 | - |
| **Всего тестов** | **543** | **100%** |

---

## ✅ Критерии полноты покрытия

### Минимальные требования к покрытию правила

Каждое правило должно содержать:

1. **Позитивные сценарии (минимум 4-8):**
   - [x] Основной сценарий использования
   - [x] Варианты с разными входными данными
   - [x] Разные форматы данных
   - [x] Специфические маркеры правила

2. **Негативные сценарии (минимум 4-10):**
   - [x] Отсутствие обязательных маркеров
   - [x] Неправильное направление (INCOMING/OUTGOING)
   - [x] Null/пустые значения
   - [x] Конфликтующие условия

3. **Граничные значения (минимум 3-5):**
   - [x] Минимальная сумма (0.01)
   - [x] Максимальная сумма (9999999.99)
   - [x] Нулевая сумма (0.00)
   - [x] Без копеек / только копейки

4. **Частные случаи (минимум 2-5):**
   - [x] Специфические комбинации полей
   - [x] Особые форматы данных
   - [x] Взаимодействие с другими правилами

---

## 🔗 Связанные документы

- [`all_rules_description.md`](../all_rules_description.md) — Полное описание всех правил
- [`rules.md`](../rules.md) — SQL-скрипты правил
- [`mapping_operation.md`](../mapping_operation.md) — Маппинг операций
- [`KAFKA_OPERATION_MAPPING.md`](../KAFKA_OPERATION_MAPPING.md) — Руководство по маппингу в Kafka

---

**Последнее обновление:** 2026-03-18  
**Статус:** ✅ Актуально
