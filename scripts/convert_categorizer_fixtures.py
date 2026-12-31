"""
Converter: ausn-categorizer/src/test/resources -> ausn-qa-project/data/categorizer

Maps developer unit test fixtures to our test data format.

Mapping:
  - operation_dto.{rule}.json  -> body (input operation)
  - categorized_operation.{rule}.json -> expected (categorizer output)

Usage:
    python scripts/convert_categorizer_fixtures.py --source <path-to-cloned-repo>
"""

import argparse
import json
from pathlib import Path


# Mapping from filename pattern to rule name
RULE_PATTERN_MAP = {
    "employee_payments_4_10": "EMPLOYEE_PAYMENTS_4_10",
    "incoming_from_business_4_1_2": "INCOMING_FROM_BUSINESS_4_1_2",
    "incoming_from_individual_4_1_3": "INCOMING_FROM_INDIVIDUAL_4_1_3",
    "incoming_vat_split_4_1_2": "INCOMING_VAT_SPLIT_4_1_2",
    "outgoing_goods_services_4_1_1": "OUTGOING_GOODS_SERVICES_4_1_1",
    "outgoing_gov_realty_4_1_1": "OUTGOING_GOV_REALTY_4_1_1",
    "outgoing_gov_rent_4_1_1": "OUTGOING_GOV_RENT_4_1_1",
    "outgoing_foreign_4_1_1": "OUTGOING_FOREIGN_4_1_1",
    "acquiring": "ACQUIRING",
    "acquiring_30233_4_4_1": "ACQUIRING_30233_4_4_1",
    "cash_deposit_4_9_2": "CASH_DEPOSIT_4_9_2",
    "cash_withdrawal_4_9_1": "CASH_WITHDRAWAL_4_9_1",
    "corporate_card_purchase_4_3_1": "CORPORATE_CARD_PURCHASE_4_3_1",
    "corporate_card_refund_4_5_3": "CORPORATE_CARD_REFUND_4_5_3",
    "deposit_interest_incoming_4_13_2": "DEPOSIT_INTEREST_INCOMING_4_13_2",
    "deposit_return_incoming_4_18_6": "DEPOSIT_RETURN_INCOMING_4_18_6",
    "dividends_incoming_4_19_2": "DIVIDENDS_INCOMING_4_19_2",
    "dividends_outgoing_4_19_1": "DIVIDENDS_OUTGOING_4_19_1",
    "earnest_payment_outgoing_4_18_4": "EARNEST_PAYMENT_OUTGOING_4_18_4",
    "ens": "ENS",
    "excess_payment_refund_4_14_3_1": "EXCESS_PAYMENT_REFUND_4_14_3_1",
    "excess_payment_refund_4_14_3_2": "EXCESS_PAYMENT_REFUND_4_14_3_2",
    "excess_payment_refund_4_14_3_3": "EXCESS_PAYMENT_REFUND_4_14_3_3",
    "excess_payment_refund_4_14_3_4": "EXCESS_PAYMENT_REFUND_4_14_3_4",
    "gratuitous_receipt_incoming_4_20_2": "GRATUITOUS_RECEIPT_INCOMING_4_20_2",
    "humanitarian_technical_aid_incoming_4_23_7": "HUMANITARIAN_TECHNICAL_AID_INCOMING_4_23_7",
    "incoming_from_foreign_contractor_4_1_4": "INCOMING_FROM_FOREIGN_CONTRACTOR_4_1_4",
    "incoming_refund": "INCOMING_REFUND",
    "issuing_advance_to_employee_4_16_1": "ISSUING_ADVANCE_TO_EMPLOYEE_4_16_1",
    "loan_interest_outgoing_4_11_2": "LOAN_INTEREST_OUTGOING_4_11_2",
    "loan_interest_to_contractor_4_11_5": "LOAN_INTEREST_TO_CONTRACTOR_4_11_5",
    "loan_interest_from_contractor_incoming_4_11_9": "LOAN_INTEREST_FROM_CONTRACTOR_INCOMING_4_11_9",
    "loan_issuance_4_11_7": "LOAN_ISSUANCE_4_11_7",
    "loan_principal_repayment_4_11_6": "LOAN_PRINCIPAL_REPAYMENT_4_11_6",
    "loan_principal_repayment_from_contractor_4_11_8": "LOAN_PRINCIPAL_REPAYMENT_FROM_CONTRACTOR_4_11_8",
    "not_tax_base_tax_payment_4_8_2_1": "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_1",
    "not_tax_base_tax_payment_4_8_2_10": "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_10",
    "not_tax_base_tax_payment_4_8_2_2": "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_2",
    "not_tax_base_tax_payment_4_8_2_3": "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_3",
    "not_tax_base_tax_payment_4_8_2_4": "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_4",
    "not_tax_base_tax_payment_4_8_2_5": "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_5",
    "not_tax_base_tax_payment_4_8_2_6": "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_6",
    "not_tax_base_tax_payment_4_8_2_7": "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7",
    "not_tax_base_tax_payment_4_8_2_8": "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_8",
    "not_tax_base_tax_payment_4_8_2_9": "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_9",
    "outgoing": "SIMPLE_OUTGOING",
    "outgoing_free_transfer_4_20_1": "OUTGOING_FREE_TRANSFER_4_20_1",
    "outgoing_leasing_4_1_1": "OUTGOING_LEASING_4_1_1",
    "outgoing_refund": "OUTGOING_REFUND",
    "outgoing_return_of_income_4_5_1": "OUTGOING_RETURN_OF_INCOME_4_5_1",
    "rf_budget_system_payments_4_14_1_1": "RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_1",
    "rf_budget_system_payments_4_14_1_2": "RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_2",
    "rf_budget_system_payments_4_14_1_3": "RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_3",
    "rf_budget_system_payments_4_14_1_4": "RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4",
    "return_advance_from_employee_4_16_2": "RETURN_ADVANCE_FROM_EMPLOYEE_4_16_2",
    "sbp_incoming_4_2_2": "SBP_INCOMING_4_2_2",
    "sbp_outgoing_4_2_1": "SBP_OUTGOING_4_2_1",
    "security_deposit_incoming_4_18_1": "SECURITY_DEPOSIT_INCOMING_4_18_1",
    "security_deposit_refund_outgoing_4_18_2": "SECURITY_DEPOSIT_REFUND_OUTGOING_4_18_2",
    "security_guarantee_refund_incoming_4_18_5": "SECURITY_GUARANTEE_REFUND_INCOMING_4_18_5",
    "self_payout": "SELF_PAYOUT",
    "special_markup_plus_b_incoming": "SPECIAL_MARKUP_PLUS_B_INCOMING",
    "special_markup_plus_b_outgoing": "SPECIAL_MARKUP_PLUS_B_OUTGOING",
    "special_markup_plus_n": "SPECIAL_MARKUP_PLUS_N",
    "special_markup_plus_p": "SPECIAL_MARKUP_PLUS_P",
    "special_markup_plus_r": "SPECIAL_MARKUP_PLUS_R",
    "state_support_incoming_4_21_5": "STATE_SUPPORT_INCOMING_4_21_5",
    "tax_overpayment_interest_incoming_4_8_6": "TAX_OVERPAYMENT_INTEREST_INCOMING_4_8_6",
    "taxes_fees_refund_4_8_5": "TAXES_FEES_REFUND_4_8_5",
    "transfer_yourself": "TRANSFER_YOURSE LF",
}


def extract_rule_name(filename: str) -> str | None:
    """Extract rule name from filename like 'categorized_operation.employee_payments_4_10.json'"""
    name = filename.replace("categorized_operation.", "").replace("operation_dto.", "").replace(".json", "")
    return RULE_PATTERN_MAP.get(name)


def convert_operation_dto_to_body(source_path: Path) -> dict:
    """Convert operation_dto.json to our body format."""
    with source_path.open(encoding="utf-8") as f:
        data = json.load(f)

    return {
        "type": "OPERATION",
        "body": data.get("body", {}),
    }


def convert_categorized_to_expected(source_path: Path, rule_name: str) -> dict:
    """Convert categorized_operation.json to our expected format."""
    with source_path.open(encoding="utf-8") as f:
        data = json.load(f)

    markup_items = data.get("markupItems", [])

    return {
        "expected": {
            "ruleName": rule_name,
            "markupItems": markup_items,
        },
    }


def create_merged_file(operation_dto_path: Path, categorized_path: Path, rule_name: str) -> dict:
    """Create merged file in our format."""
    body_data = convert_operation_dto_to_body(operation_dto_path)

    with categorized_path.open(encoding="utf-8") as f:
        categorized = json.load(f)

    markup_items = categorized.get("markupItems", [])

    return {
        "type": "OPERATION",
        "body": body_data["body"],
        "description": "Reference test from ausn-categorizer/src/test",
        "ruleName": rule_name,
        "expected": {
            "ruleName": rule_name,
            "markupItems": markup_items,
        },
    }


def main():
    parser = argparse.ArgumentParser(description="Convert categorizer fixtures to our format")
    parser.add_argument("--source", required=True, help="Path to cloned ausn-categorizer repo")
    parser.add_argument("--output", default=None, help="Output directory (default: data/categorizer)")
    args = parser.parse_args()

    source_path = Path(args.source)
    output_path = Path(args.output) if args.output else Path("data/categorizer")

    operation_dir = source_path / "src/test/resources/se/exampleorg/integratorcategorizer/json/operation"

    if not operation_dir.exists():
        print(f"ERROR: Operation directory not found: {operation_dir}")
        return

    converted_count = 0
    skipped_count = 0

    for op_file in operation_dir.glob("operation_dto.*.json"):
        rule_key = op_file.stem.replace("operation_dto.", "")

        if rule_key not in RULE_PATTERN_MAP:
            skipped_count += 1
            continue

        rule_name = RULE_PATTERN_MAP[rule_key]

        cat_file = operation_dir / f"categorized_operation.{rule_key}.json"

        if not cat_file.exists():
            print(f"SKIP: {rule_key} - no categorized_operation file")
            skipped_count += 1
            continue

        try:
            merged = create_merged_file(op_file, cat_file, rule_name)

            output_dir = output_path / rule_name
            output_dir.mkdir(parents=True, exist_ok=True)

            existing_files = list(output_dir.glob("*.json"))
            next_num = len(existing_files) + 1
            case_name = f"REF{next_num:02d}"

            output_file = output_dir / f"{case_name}.json"

            with output_file.open("w", encoding="utf-8") as f:
                json.dump(merged, f, ensure_ascii=False, indent=2)

            print(f"CONVERTED: {rule_name}/{case_name}.json")
            converted_count += 1

        except Exception as e:
            print(f"ERROR: {rule_key} - {e}")
            skipped_count += 1

    print("\n=== Summary ===")
    print(f"Converted: {converted_count}")
    print(f"Skipped: {skipped_count}")
    print(f"Output: {output_path}")


if __name__ == "__main__":
    main()
