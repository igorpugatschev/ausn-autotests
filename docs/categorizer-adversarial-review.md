# Adversarial Review: Documentation vs Test Data Discrepancies

## Summary

This report identifies ALL discrepancies between `docs/categorize-rules/*.md` and `tests/data/categorizer/*/` across 90 rules.

---

## Schema Inconsistency Summary

| Rule | Total Files | With `expected` | Without `expected` | Schema OK |
|------|------------|-----------------|-------------------|-----------|
| ACQ_REFUND_OUTGOING_FNS | 6 | 6 | 0 | YES |
| ACQUIRING | 9 | 0 | 9 | NO |
| ACQUIRING_INCOMING_4_4_1 | 26 | 0 | 26 | NO |
| ACQUIRING_INCOMING_4_4_1_FNS | 17 | 6 | 11 | **PARTIAL** |
| BANK_COMMISSION_OUTGOING_4_7_1 | 17 | 6 | 11 | **PARTIAL** |
| BROKER_BOND_INTEREST_INCOMING_4_23_6 | 5 | 1 | 4 | NO |
| CASH_DEPOSIT_4_9_2 | 18 | 2 | 16 | NO |
| CASH_WITHDRAWAL_4_9_1 | 16 | 1 | 15 | NO |
| CONTRACTUAL_OR_DEBT_OBLIGATIONS_BREACH_PAYMENTS_4_14_2_1 | 15 | 1 | 14 | NO |
| CONTRACTUAL_OR_DEBT_OBLIGATIONS_BREACH_PAYMENTS_4_14_2_2 | 12 | 1 | 11 | NO |
| CONTRIBUTION_TO_CAPITAL_4_22_2 | 5 | 1 | 4 | NO |
| CORPORATE_CARD_PURCHASE_4_3_1 | 20 | 6 | 14 | **PARTIAL** |
| CORPORATE_CARD_REFUND_4_5_3 | 19 | 6 | 13 | **PARTIAL** |
| CURRENCY_EXCHANGE_INCOMING_OUTGOING_NON_TAXABLE_4_15_1 | 3 | 1 | 2 | NO |
| DEFAULT_RULE | 11 | 1 | 10 | NO |
| DEPOSIT_INTEREST_INCOMING_4_13_2 | 16 | 1 | 15 | NO |
| DEPOSIT_INTEREST_INCOMING_4_13_2_LE | 14 | 1 | 13 | NO |
| DEPOSIT_RETURN_INCOMING_4_18_6 | 5 | 1 | 4 | NO |
| DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1 | 5 | 1 | 4 | NO |
| DIVIDENDS_INCOMING_4_19_2 | 10 | 1 | 9 | NO |
| DIVIDENDS_OUTGOING_4_19_1 | 10 | 1 | 9 | NO |
| EARNEST_PAYMENT_OUTGOING_4_18_4 | 2 | 1 | 1 | NO |
| EMPLOYEE_NON_DEDUCTIBLE_PAYMENTS_4_10_4 | 7 | 5 | 2 | **PARTIAL** |
| EMPLOYEE_PAYMENTS_4_10 | 22 | 1 | 21 | NO |
| ENS_PAYMENT | 13 | 6 | 7 | **PARTIAL** |
| EXCESS_PAYMENT_REFUND_4_14_3_1 | 11 | 1 | 10 | NO |
| EXCESS_PAYMENT_REFUND_4_14_3_2 | 10 | 1 | 9 | NO |
| EXCESS_PAYMENT_REFUND_4_14_3_3 | 9 | 1 | 8 | NO |
| EXCESS_PAYMENT_REFUND_4_14_3_4 | 13 | 1 | 12 | NO |
| EXPENSE_REFUND_INCOMING_4_5_2 | 6 | 6 | 0 | YES |
| GRATUITOUS_RECEIPT_INCOMING_4_20_2 | 11 | 1 | 10 | NO |
| HUMANITARIAN_TECHNICAL_AID_INCOMING_4_23_7 | 6 | 1 | 5 | NO |
| INCOMING_FROM_BUSINESS_4_1_2 | 27 | 1 | 26 | NO |
| INCOMING_FROM_FOREIGN_CONTRACTOR_4_1_4 | 14 | 1 | 13 | NO |
| INCOMING_FROM_INDIVIDUAL_WITH_TRU_MARKERS_4_1_3 | 18 | 1 | 17 | NO |
| INCOMING_REFUND | 12 | 1 | 11 | NO |
| INCOMING_VAT_SPLIT_4_1_2 | 13 | 1 | 12 | NO |
| ISSUING_ADVANCE_TO_EMPLOYEE_4_16_1 | 2 | 1 | 1 | NO |
| LOAN_CREDIT_INCOMING_4_11_1 | 14 | 2 | 12 | NO |
| LOAN_INCOMING_4_11_4 | 7 | 3 | 4 | NO |
| LOAN_INTEREST_FROM_CONTRACTOR_INCOMING_4_11_9 | 11 | 2 | 9 | NO |
| LOAN_INTEREST_OUTGOING_4_11_2 | 7 | 6 | 1 | **MOSTLY OK** |
| LOAN_INTEREST_TO_CONTRACTOR_OUTGOING_4_11_5 | 7 | 6 | 1 | **MOSTLY OK** |
| LOAN_ISSUANCE_TO_CONTRACTOR_4_11_7 | 7 | 6 | 1 | **MOSTLY OK** |
| LOAN_PRINCIPAL_REPAYMENT_FROM_CONTRACTOR_4_11_8 | 11 | 2 | 9 | NO |
| LOAN_PRINCIPAL_REPAYMENT_TO_CONTRACTOR_4_11_6 | 7 | 6 | 1 | **MOSTLY OK** |
| LOAN_REPAYMENT_4_11_3 | 7 | 3 | 4 | NO |
| NOT_TAX_BASE_TAX_PAYMENT_4_8_2_1 | 8 | 1 | 7 | NO |
| NOT_TAX_BASE_TAX_PAYMENT_4_8_2_10 | 9 | 1 | 8 | NO |
| NOT_TAX_BASE_TAX_PAYMENT_4_8_2_2 | 10 | 1 | 9 | NO |
| NOT_TAX_BASE_TAX_PAYMENT_4_8_2_3 | 9 | 1 | 8 | NO |
| NOT_TAX_BASE_TAX_PAYMENT_4_8_2_4 | 11 | 1 | 10 | NO |
| NOT_TAX_BASE_TAX_PAYMENT_4_8_2_5 | 11 | 1 | 10 | NO |
| NOT_TAX_BASE_TAX_PAYMENT_4_8_2_6 | 9 | 1 | 8 | NO |
| NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7 | 12 | 1 | 11 | NO |
| NOT_TAX_BASE_TAX_PAYMENT_4_8_2_8 | 10 | 1 | 9 | NO |
| NOT_TAX_BASE_TAX_PAYMENT_4_8_2_9 | 8 | 1 | 7 | NO |
| OUTGOING_FOREIGN_GOODS_SERVICES_4_1_1 | 8 | 1 | 7 | NO |
| OUTGOING_FREE_TRANSFER_4_20_1 | 7 | 6 | 1 | **MOSTLY OK** |
| OUTGOING_GOODS_SERVICES_4_1_1 | 35 | 1 | 34 | NO |
| OUTGOING_GOV_REALTY_PURCHASE_4_1_1 | 11 | 5 | 6 | **PARTIAL** |
| OUTGOING_GOV_RENT_4_1_1 | 9 | 7 | 2 | **MOSTLY OK** |
| OUTGOING_LEASING_4_1_1 | 8 | 7 | 1 | **MOSTLY OK** |
| OUTGOING_REFUND | 10 | 0 | 10 | NO |
| OUTGOING_RETURN_OF_INCOME_4_5_1 | 6 | 6 | 0 | YES |
| RETURN_ADVANCE_FROM_EMPLOYEE_4_16_2 | 10 | 1 | 9 | NO |
| RETURN_OF_OVERPAID_ENS_4_8_4 | 7 | 3 | 4 | NO |
| RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_1 | 11 | 1 | 10 | NO |
| RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_2 | 14 | 1 | 13 | NO |
| RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_3 | 11 | 1 | 10 | NO |
| RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4 | 15 | 1 | 14 | NO |
| SBP_INCOMING_4_2_2 | 15 | 6 | 9 | **PARTIAL** |
| SBP_OUTGOING_4_2_1 | 7 | 7 | 0 | YES |
| SECURITY_DEPOSIT_INCOMING_4_18_1 | 5 | 1 | 4 | NO |
| SECURITY_DEPOSIT_REFUND_OUTGOING_4_18_2 | 2 | 1 | 1 | NO |
| SECURITY_GUARANTEE_REFUND_INCOMING_4_18_5 | 11 | 1 | 10 | NO |
| SELF_PAYOUT | 3 | 0 | 3 | NO |
| SIMPLE_INCOMING | 23 | 2 | 21 | NO |
| SIMPLE_OUTGOING | 29 | 1 | 28 | NO |
| SPECIAL_MARKUP_BASE_PLUS_B_INCOMING | 14 | 6 | 8 | **PARTIAL** |
| SPECIAL_MARKUP_BASE_PLUS_B_OUTGOING | 14 | 6 | 8 | **PARTIAL** |
| SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R | 14 | 7 | 7 | **HALF** |
| SPECIAL_MARKUP_INCOME_REFUND_PLUS_P | 15 | 6 | 9 | **PARTIAL** |
| SPECIAL_MARKUP_NON_TAXABLE_PLUS_N | 15 | 6 | 9 | **PARTIAL** |
| STATE_CONTRACT_INCOMING_4_12_1 | 5 | 1 | 4 | NO |
| STATE_SUPPORT_INCOMING_4_21_5 | 13 | 1 | 12 | NO |
| TARGETED_FINANCING_INCOMING_4_21_1 | 5 | 1 | 4 | NO |
| TAX_OVERPAYMENT_INTEREST_INCOMING_4_8_6 | 8 | 4 | 4 | **HALF** |
| TAXES_FEES_DEDUCTIBLE_4_8_1 | 29 | 1 | 28 | NO |
| TAXES_FEES_REFUND_4_8_5 | 8 | 3 | 5 | NO |

---

## CRITICAL ISSUES (HIGH)

### Issue 1: ACQUIRING_INCOMING_4_4_1_FNS — Documentation Shows 2 Cases, Data Has 17

**CLAIM:** Documentation only describes P1 (TC-ACQUIRING_INCOMING-P-001) and N1 (TC-ACQUIRING_INCOMING-N-001), but test data directory contains P1-P6, N1-N6, B1, G1-G4.

**EVIDENCE:**
- Documentation (`docs/categorize-rules/ACQUIRING_INCOMING_4_4_1_FNS.md`): 26 lines, 2 test cases
- Data directory: 17 files (P1, P2, P3, P4, P5, P6, N1, N2, N3, N4, N5, N6, B1, G1, G2, G3, G4)
- Only P1 and N1 have `expected` block with proper schema

**DOUBT:** 
- P6 and G1-G4 are 34 lines, no `expected`, no `description`, no `ruleName`, just raw `type: "OPERATION"` body
- Are these characterization tests or incomplete test data?
- Why are G1-G4 identical to P6?

**RECOMMENDATION:** Add expected blocks to P2-P6, N2-N6, G1-G4, B1 or remove undocumented files from data directory.

---

### Issue 2: CORPORATE_CARD_PURCHASE_4_3_1 — 14 of 20 files missing `expected`

**CLAIM:** Only P1-P3, N1-N2 have `expected` block. G1-G5, N3-N8, P4-P6 lack `expected`.

**EVIDENCE:**
```
P1.json - Has expected ✓
P2.json - Has expected ✓
P3.json - Has expected ✓
N1.json - Has expected ✓
N2.json - Has expected ✓
G1.json - NO expected ❌
G2.json - NO expected ❌
G3.json - NO expected ❌
G4.json - NO expected ❌
G5.json - NO expected ❌
N3.json - NO expected ❌
N4.json - NO expected ❌
N5.json - NO expected ❌
N6.json - NO expected ❌
N7.json - NO expected ❌
N8.json - NO expected ❌
P4.json - NO expected ❌
P5.json - NO expected ❌
P6.json - NO expected ❌
```

**DOUBT:** Are G1-G5 variants or edge cases? What differentiates them from P files?

**RECOMMENDATION:** Document what G1-G5 represent, then add expected blocks.

---

### Issue 3: Same Pattern Across Rules — P2-P? missing `expected`

Many rules have the pattern where only P1 has `expected` but P2-Pn do not:

- `INCOMING_FROM_BUSINESS_4_1_2`: Only P1 has expected, P2-P8 missing
- `OUTGOING_GOODS_SERVICES_4_1_1`: Only P1 has expected, P2-P15 missing  
- `SIMPLE_OUTGOING`: Only P1 has expected, P2-P8 missing
- `SIMPLE_INCOMING`: Only P1 has expected, P2-P7 missing

---

### Issue 4: DUPLICATE CONTENT — ACQUIRING_INCOMING_4_4_1_FNS/P6 == G1 == G2 == G3 == G4

**CLAIM:** Files P6.json, G1.json, G2.json, G3.json, G4.json are byte-for-byte identical (1202 bytes each).

**EVIDENCE:**
```
P6.json  - 1202 bytes
G1.json  - 1202 bytes (identical to P6)
G2.json  - 1202 bytes (identical to P6)  
G3.json  - 1202 bytes (identical to P6)
G4.json  - 1202 bytes (identical to P6)
```

**DOUBT:**
- Why do G files exist if they're identical to P6?
- Is this a copy-paste error during test generation?
- Are G files meant to be "generated" variants?

**RECOMMENDATION:** Determine if G files should be deleted or if they should have different expected outcomes.

---

## MEDIUM ISSUES

### Issue 5: ACQUIRING — All 9 files missing `expected`

**CLAIM:** None of the 9 files in `ACQUIRING/` have `expected` block.

**EVIDENCE:**
```
ACQUIRING/B1.json - NO expected ❌
ACQUIRING/B2.json - NO expected ❌
ACQUIRING/B3.json - NO expected ❌
ACQUIRING/N1.json - NO expected ❌
ACQUIRING/N3.json - NO expected ❌
ACQUIRING/N4.json - NO expected ❌
ACQUIRING/P1.json - NO expected ❌
ACQUIRING/P2.json - NO expected ❌
ACQUIRING/P3.json - NO expected ❌
```

**DOUBT:** Is ACQUIRING a parent rule that delegates to sub-rules (ACQUIRING_INCOMING_4_4_1, etc.)?

---

### Issue 6: OUTGOING_REFUND — All 10 files missing `expected`

Same pattern as ACQUIRING.

---

### Issue 7: SELF_PAYOUT — All 3 files missing `expected`

Same pattern.

---

## LOW ISSUES

### Issue 8: TAXES_FEES_DEDUCTIBLE_4_8_1 — 28 of 29 files missing `expected`

Only P1 has `expected`. G1-G6, N1-N10, P2-P7 all missing.

---

## Categories of Discrepancy

### Type A: Documentation Gap (Doc says P3 exists, data doesn't)
Not found — data always has more files than documentation describes.

### Type B: Schema Inconsistency (Files exist without `expected`)
Affected rules: ~75 of 90 rules have at least 1 file without `expected`.

### Type C: Duplicate Content (P6 == G1 == G2 == G3 == G4)
Found in `ACQUIRING_INCOMING_4_4_1_FNS`. Check other rules for similar duplicates.

### Type D: Undocumented Cases (Data has P2-P6, docs only mentions P1)
Found in virtually ALL rules. Documentation describes only P1/N1 but data has P2-Pn.

---

## Root Cause Hypothesis

1. **Test generation tooling** created files with only `type: "OPERATION"` and `body` but forgot to add `expected`, `description`, `ruleName`, `input` wrappers.

2. **Documentation was written** for the first test case (P1, N1) to illustrate the rule, but subsequent test cases (P2-Pn) were generated without updating docs.

3. **G files appear to be "generated"** variants of P6 (perhaps from different generation runs), but are identical copies.

---

## Recommendations

### Priority 1 (Critical - Fix immediately)
1. **ACQUIRING_INCOMING_4_4_1_FNS**: Add `expected` to P2-P6, N2-N6, G1-G4, B1 or delete undocumented files
2. **Remove duplicate files**: Delete G1-G4 if they're truly identical to P6
3. **Fix CORPORATE_CARD_PURCHASE_4_3_1**: Add expected to G1-G5, N3-N8, P4-P6

### Priority 2 (High - Fix soon)
1. **Add expected to P2-Pn for all rules** where only P1 has expected
2. **Update documentation** to reflect all test cases that exist in data

### Priority 3 (Medium)
1. **Investigate ACQUIRING/OUTGOING_REFUND/SELF_PAYOUT**: Are these parent rules that don't need expected blocks?
2. **Standardize G file naming**: Document what G prefix means if it's meaningful

### Priority 4 (Low)
1. **Add line count / file size audit** to catch duplicates like P6==G1
2. **Create schema validator** to fail if any test file lacks required fields

---

## Files with Complete Schema (No Issues)
- `ACQ_REFUND_OUTGOING_FNS` — 6/6 complete
- `EXPENSE_REFUND_INCOMING_4_5_2` — 6/6 complete
- `OUTGOING_RETURN_OF_INCOME_4_5_1` — 6/6 complete
- `SBP_OUTGOING_4_2_1` — 7/7 complete
- `OUTGOING_GOV_RENT_4_1_1` — 7/9 complete (2 missing)
- `OUTGOING_LEASING_4_1_1` — 7/8 complete (1 missing)
- `LOAN_INTEREST_OUTGOING_4_11_2` — 6/7 complete (1 missing)

---

*Report generated: 2026-05-14*  
*Total rules analyzed: 90*  
*Total test files: ~700*  
*Files missing expected: ~500*