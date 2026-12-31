#!/usr/bin/env python3
"""
Отчёт о покрытии тест-кейсов Python-тестами.

Проверяет соответствие:
1. Тест-кейсы (docs/test-cases/) → Python-тесты (tests/api/)
2. Наличие Allure-аннотаций
3. Ссылки в docstring

Использование:
    # Проверить все UC
    python scripts/tools/test_coverage.py --all

    # Проверить конкретный UC
    python scripts/tools/test_coverage.py --uc UC-10

    # Проверить с отчётом
    python scripts/tools/test_coverage.py --all --report

    # JSON вывод
    python scripts/tools/test_coverage.py --all --json
"""

import argparse
import json
import re
import sys
from dataclasses import dataclass
from dataclasses import field
from pathlib import Path
from typing import Any


@dataclass
class TestCoverage:
    """Test coverage information."""

    tc_file: str
    tc_name: str
    uc: str
    python_test: str | None = None
    python_file: str | None = None
    allure_feature: str | None = None
    allure_story: str | None = None
    allure_severity: str | None = None
    has_docstring: bool = False
    status: str = "MIGRATED"  # MIGRATED, PENDING, NOT_FOUND


@dataclass
class UCCoverage:
    """Use Case coverage summary."""

    uc: str
    total_tests: int = 0
    migrated: int = 0
    pending: int = 0
    tests: list[TestCoverage] = field(default_factory=list)

    @property
    def percentage(self) -> float:
        """Get migration percentage."""
        if self.total_tests == 0:
            return 0.0
        return (self.migrated / self.total_tests) * 100


def find_test_cases(docs_dir: Path, uc_filter: str | None = None) -> list[Path]:
    """Find all test case files."""
    pattern = f"test-cases/{uc_filter}*/TC-*.md" if uc_filter else "test-cases/UC-*/TC-*.md"

    return list(docs_dir.glob(pattern))


def parse_test_case(file_path: Path) -> dict[str, Any]:
    """
    Parse test case file and extract metadata.

    Returns:
        Dictionary with tc_name, uc, etc.
    """
    try:
        content = file_path.read_text(encoding="utf-8")
    except Exception as e:
        print(f"⚠️  Ошибка чтения {file_path}: {e}")
        return {}

    # Extract TC name from filename
    tc_name = file_path.stem  # e.g., TC-UC-10_01

    # Extract UC from filename or content
    uc_match = re.search(r"UC-(\d+)", file_path.name)
    uc = f"UC-{uc_match.group(1)}" if uc_match else "UNKNOWN"

    # Check for Python test reference in content
    python_test = None
    python_file = None

    # Look for Python test section
    if "### Python (автотесты)" in content or "## 🔗 Python-автотесты" in content:
        # Extract test name from table
        test_match = re.search(r"\*\*Тест\*\*\s*\|\s*`(\w+)`", content)
        if test_match:
            python_test = test_match.group(1)

        # Extract file from table
        file_match = re.search(r"\*\*Файл\*\*\s*\|\s*`([^`]+)`", content)
        if file_match:
            python_file = file_match.group(1)

    return {
        "tc_file": str(file_path),
        "tc_name": tc_name,
        "uc": uc,
        "python_test": python_test,
        "python_file": python_file,
    }


def find_python_tests(tests_dir: Path) -> dict[str, dict[str, Any]]:
    """
    Find all Python tests and extract Allure annotations.

    Returns:
        Dictionary: {test_name: {file, allure_feature, allure_story, allure_severity, has_docstring}}
    """
    python_tests = {}

    if not tests_dir.exists():
        print(f"⚠️  Директория тестов не найдена: {tests_dir}")
        return python_tests

    for py_file in tests_dir.glob("**/test_*.py"):
        try:
            content = py_file.read_text(encoding="utf-8")
            relative_path = str(py_file.relative_to(tests_dir.parent))

            # Find test functions
            test_funcs = re.finditer(r"def (test_[^(]+)\(", content)

            for match in test_funcs:
                test_name = match.group(1)
                start_pos = match.start()

                # Get context (±1000 chars)
                context_start = max(0, start_pos - 1000)
                context_end = min(len(content), start_pos + 1000)
                context = content[context_start:context_end]

                # Extract Allure annotations
                allure_feature = re.search(
                    r'@allure\.feature\(["\']([^"\']+)["\']\)',
                    context,
                )

                allure_story = re.search(
                    r'@allure\.story\(["\']([^"\']+)["\']\)',
                    context,
                )

                allure_severity = re.search(
                    r"@allure\.severity\(allure\.severity_level\.(\w+)\)",
                    context,
                )

                allure_title = re.search(
                    r'@allure\.title\(["\']([^"\']+)["\']\)',
                    context,
                )

                # Check for docstring
                has_docstring = bool(re.search(r'def test_\w+\([^)]*\)\s*:\s*"""', context))

                python_tests[test_name] = {
                    "file": relative_path,
                    "allure_feature": allure_feature.group(1) if allure_feature else None,
                    "allure_story": allure_story.group(1) if allure_story else None,
                    "allure_severity": allure_severity.group(1) if allure_severity else None,
                    "allure_title": allure_title.group(1) if allure_title else None,
                    "has_docstring": has_docstring,
                }

        except Exception as e:
            print(f"⚠️  Ошибка чтения {py_file}: {e}")

    return python_tests


def check_coverage(
    test_cases: list[Path],
    python_tests: dict[str, dict[str, Any]],
) -> dict[str, UCCoverage]:
    """
    Check coverage of test cases by Python tests.

    Returns:
        Dictionary: {uc: UCCoverage}
    """
    uc_coverage: dict[str, UCCoverage] = {}

    for tc_file in test_cases:
        tc_info = parse_test_case(tc_file)
        if not tc_info:
            continue

        uc = tc_info["uc"]

        # Initialize UC coverage
        if uc not in uc_coverage:
            uc_coverage[uc] = UCCoverage(uc=uc)

        # Create test coverage
        coverage = TestCoverage(
            tc_file=tc_info["tc_file"],
            tc_name=tc_info["tc_name"],
            uc=uc,
        )

        # Check if Python test is referenced in test case
        if tc_info["python_test"]:
            python_test_name = tc_info["python_test"]

            if python_test_name in python_tests:
                # Python test found
                py_info = python_tests[python_test_name]
                coverage.python_test = python_test_name
                coverage.python_file = py_info["file"]
                coverage.allure_feature = py_info["allure_feature"]
                coverage.allure_story = py_info["allure_story"]
                coverage.allure_severity = py_info["allure_severity"]
                coverage.has_docstring = py_info["has_docstring"]
                coverage.status = "MIGRATED"

                uc_coverage[uc].migrated += 1
            else:
                # Python test referenced but not found
                coverage.status = "NOT_FOUND"
                uc_coverage[uc].pending += 1
        else:
            # No Python test reference
            coverage.status = "PENDING"
            uc_coverage[uc].pending += 1

        uc_coverage[uc].total_tests += 1
        uc_coverage[uc].tests.append(coverage)

    return uc_coverage


def print_coverage_report(uc_coverage: dict[str, UCCoverage]) -> None:
    """Print coverage report to console."""
    print("\n" + "=" * 80)
    print("📊 ОТЧЁТ О ПОКРЫТИИ ТЕСТ-КЕЙСОВ PYTHON-ТЕСТАМИ")
    print("=" * 80)

    total_tests = 0
    total_migrated = 0

    for uc in sorted(uc_coverage.keys()):
        coverage = uc_coverage[uc]
        total_tests += coverage.total_tests
        total_migrated += coverage.migrated

        # Print UC summary
        status_icon = "✅" if coverage.percentage == 100 else "🟡" if coverage.percentage > 0 else "⏳"
        print(f"\n{status_icon} {uc}: {coverage.migrated}/{coverage.total_tests} ({coverage.percentage:.1f}%)")

        # Print test details
        for test in coverage.tests:
            icon = "✅" if test.status == "MIGRATED" else "❌" if test.status == "NOT_FOUND" else "⏳"
            print(f"   {icon} {test.tc_name}")

            if test.python_test:
                print(f"      → {test.python_test} ({test.python_file})")

                if test.allure_feature:
                    print(f"      🏷️  Allure: {test.allure_feature}")

                if test.allure_severity:
                    print(f"      ⚡ Severity: {test.allure_severity}")

    # Print overall summary
    overall_percentage = (total_migrated / total_tests * 100) if total_tests > 0 else 0

    print("\n" + "=" * 80)
    print(f"📈 ОБЩИЙ ПРОГРЕСС: {total_migrated}/{total_tests} ({overall_percentage:.1f}%)")
    print("=" * 80)


def generate_json_report(uc_coverage: dict[str, UCCoverage]) -> dict[str, Any]:
    """Generate JSON report."""
    total_tests = sum(uc.total_tests for uc in uc_coverage.values())
    total_migrated = sum(uc.migrated for uc in uc_coverage.values())

    return {
        "summary": {
            "total_tests": total_tests,
            "migrated": total_migrated,
            "pending": total_tests - total_migrated,
            "percentage": round((total_migrated / total_tests * 100) if total_tests > 0 else 0, 2),
        },
        "use_cases": {
            uc: {
                "total": coverage.total_tests,
                "migrated": coverage.migrated,
                "percentage": round(coverage.percentage, 2),
                "tests": [
                    {
                        "tc_name": test.tc_name,
                        "status": test.status,
                        "python_test": test.python_test,
                        "python_file": test.python_file,
                        "allure_feature": test.allure_feature,
                        "allure_story": test.allure_story,
                        "allure_severity": test.allure_severity,
                        "has_docstring": test.has_docstring,
                    }
                    for test in coverage.tests
                ],
            }
            for uc, coverage in uc_coverage.items()
        },
    }


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Отчёт о покрытии тест-кейсов Python-тестами",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры использования:
    # Проверить все UC
    python test_coverage.py --all

    # Проверить конкретный UC
    python test_coverage.py --uc UC-10

    # Проверить с JSON отчётом
    python test_coverage.py --all --json
        """,
    )

    parser.add_argument(
        "--uc",
        type=str,
        help="Проверить конкретный UC (например, UC-10)",
    )

    parser.add_argument(
        "--all",
        action="store_true",
        help="Проверить все UC",
    )

    parser.add_argument(
        "--json",
        action="store_true",
        help="Вывод в JSON формате",
    )

    parser.add_argument(
        "--report",
        action="store_true",
        help="Сгенерировать отчёт в .reports/coverage_report.json",
    )

    args = parser.parse_args()

    if not args.uc and not args.all:
        print("❌ Укажите --uc или --all")
        print("   python test_coverage.py --help")
        return 1

    print("🔍 Проверка покрытия тест-кейсов Python-тестами")
    print("=" * 60)

    # Paths
    project_root = Path(__file__).parent.parent.parent
    docs_dir = project_root / "docs"
    tests_dir = project_root / "tests"

    # Find test cases
    print("\n📁 Поиск тест-кейсов...")
    test_cases = find_test_cases(docs_dir, args.uc.upper() if args.uc else None)
    print(f"   Найдено тест-кейсов: {len(test_cases)}")

    # Find Python tests
    print("\n🐍 Поиск Python-тестов...")
    python_tests = find_python_tests(tests_dir)
    print(f"   Найдено Python-тестов: {len(python_tests)}")

    # Check coverage
    print("\n✅ Проверка покрытия...")
    uc_coverage = check_coverage(test_cases, python_tests)

    # Output
    if args.json:
        report = generate_json_report(uc_coverage)
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print_coverage_report(uc_coverage)

    # Save report
    if args.report:
        report_path = project_root / ".reports" / "coverage_report.json"
        report_path.parent.mkdir(exist_ok=True)

        report = generate_json_report(uc_coverage)
        with report_path.open("w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        print(f"\n💾 Отчёт сохранён: {report_path}")

    # Return status
    total_migrated = sum(uc.migrated for uc in uc_coverage.values())
    total_tests = sum(uc.total_tests for uc in uc_coverage.values())

    if total_migrated == total_tests and total_tests > 0:
        print("\n✅ Все тест-кейсы мигрированы!")
        return 0
    pending = total_tests - total_migrated
    print(f"\n⏳ Ожидает миграции: {pending} тест-кейсов")
    return 0


if __name__ == "__main__":
    sys.exit(main())
