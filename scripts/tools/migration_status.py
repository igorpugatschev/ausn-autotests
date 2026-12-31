#!/usr/bin/env python3
"""
Статус миграции Use Cases на Python-фреймворк.

Показывает прогресс миграции по каждому UC:
- Количество тест-кейсов
- Количество Python-тестов
- Процент миграции
- Дата последней миграции

Использование:
    # Общий статус
    python scripts/tools/migration_status.py

    # Детальный отчёт
    python scripts/tools/migration_status.py --detailed

    # JSON вывод
    python scripts/tools/migration_status.py --json

    # Только мигрированные UC
    python scripts/tools/migration_status.py --migrated-only
"""

import argparse
import json
import logging
import re
import sys
from dataclasses import dataclass
from dataclasses import field
from datetime import UTC
from datetime import datetime
from pathlib import Path
from typing import Any


logger = logging.getLogger(__name__)


@dataclass
class UCStatus:
    """Use Case migration status."""

    uc: str
    total_test_cases: int = 0
    python_tests: int = 0
    percentage: float = 0.0
    status: str = "TODO"  # Allowed values: TODO, IN_PROGRESS, READY
    python_file: str | None = None
    migration_date: str | None = None
    test_cases: list[str] = field(default_factory=list)
    test_names: list[str] = field(default_factory=list)


def find_test_cases(docs_dir: Path) -> dict[str, list[Path]]:
    """
    Find test cases grouped by UC.

    Returns:
        Dictionary: {uc: [test_case_files]}
    """
    uc_tests: dict[str, list[Path]] = {}

    for tc_file in docs_dir.glob("test-cases/UC-*/TC-*.md"):
        # Extract UC from directory name
        uc_match = re.search(r"UC-(\d+)", tc_file.parent.name)
        if uc_match:
            uc = f"UC-{uc_match.group(1)}"

            if uc not in uc_tests:
                uc_tests[uc] = []

            uc_tests[uc].append(tc_file)

    return uc_tests


def find_python_tests(tests_dir: Path) -> dict[str, list[dict[str, Any]]]:
    """
    Find Python tests grouped by UC (via allure.feature).

    Returns:
        Dictionary: {uc: [{test_name, file, allure_feature, ...}]}
    """
    uc_tests: dict[str, list[dict[str, Any]]] = {}

    for py_file in tests_dir.glob("**/test_*.py"):
        try:
            content = py_file.read_text(encoding="utf-8")
            relative_path = str(py_file.relative_to(tests_dir.parent))

            # Find test classes (grouped by UC)
            class_matches = re.finditer(r"class (TestUC\d+\w*):", content)

            for class_match in class_matches:
                class_name = class_match.group(1)
                class_start = class_match.start()

                # Extract UC number from class name
                uc_match = re.search(r"UC(\d+)", class_name)
                if not uc_match:
                    continue

                uc = f"UC-{uc_match.group(1)}"

                # Find allure.feature for the class
                class_context = content[max(0, class_start - 200) : class_start + 500]
                feature_match = re.search(
                    r'@allure\.feature\(["\']([^"\']+)["\']\)',
                    class_context,
                )

                # Find all test methods in class
                test_matches = re.finditer(
                    r"def (test_[^(]+)\(",
                    content[class_start:],
                )

                if uc not in uc_tests:
                    uc_tests[uc] = []

                for test_match in test_matches:
                    test_name = test_match.group(1)

                    uc_tests[uc].append(
                        {
                            "test_name": test_name,
                            "file": relative_path,
                            "class_name": class_name,
                            "allure_feature": feature_match.group(1) if feature_match else None,
                        },
                    )

        except Exception as e:
            print(f"⚠️  Ошибка чтения {py_file}: {e}")

    return uc_tests


def check_migration_date(python_file: Path) -> str | None:
    """Check if migration date is mentioned in file comments."""
    try:
        content = python_file.read_text(encoding="utf-8")

        # Look for date in comments
        date_match = re.search(r"#.*(\d{2}\.\d{2}\.\d{4})", content)
        if date_match:
            return date_match.group(1)

        # Look for Date: in docstring
        date_match = re.search(r"Date:.*?(\d{4}-\d{2}-\d{2})", content)
        if date_match:
            return date_match.group(1)

    except Exception as exc:
        logger.debug("Не удалось прочитать дату миграции из %s: %s", python_file, exc)

    return None


def determine_status(uc_status: UCStatus) -> str:
    """Determine migration status."""
    if uc_status.python_tests == 0:
        return "TODO"
    if uc_status.percentage < 100:
        return "IN_PROGRESS"
    return "READY"


def get_migration_status(
    test_cases: dict[str, list[Path]],
    python_tests: dict[str, list[dict[str, Any]]],
) -> dict[str, UCStatus]:
    """
    Get migration status for all UCs.

    Returns:
        Dictionary: {uc: UCStatus}
    """
    uc_status: dict[str, UCStatus] = {}

    # Process all UCs from test cases
    all_ucs = set(test_cases.keys()) | set(python_tests.keys())

    for uc in sorted(all_ucs):
        status = UCStatus(uc=uc)

        # Count test cases
        if uc in test_cases:
            status.total_test_cases = len(test_cases[uc])
            status.test_cases = [f.stem for f in test_cases[uc]]

        # Count Python tests
        if uc in python_tests:
            status.python_tests = len(python_tests[uc])
            status.test_names = [t["test_name"] for t in python_tests[uc]]

            # Get Python file
            if python_tests[uc]:
                status.python_file = python_tests[uc][0]["file"]

                # Check migration date
                project_root = Path(__file__).parent.parent.parent
                python_file_path = project_root / status.python_file
                status.migration_date = check_migration_date(python_file_path)

        # Calculate percentage
        if status.total_test_cases > 0:
            status.percentage = (status.python_tests / status.total_test_cases) * 100

        # Determine status
        status.status = determine_status(status)

        uc_status[uc] = status

    return uc_status


def print_status_report(
    uc_status: dict[str, UCStatus],
    detailed: bool = False,
    migrated_only: bool = False,
) -> None:
    """Print migration status report."""
    print("\n" + "=" * 80)
    print("📊 СТАТУС МИГРАЦИИ USE CASES НА PYTHON")
    print("=" * 80)

    total_test_cases = 0
    total_python_tests = 0

    for uc in sorted(uc_status.keys()):
        status = uc_status[uc]

        # Skip if not migrated and migrated_only flag is set
        if migrated_only and status.status != "READY":
            continue

        total_test_cases += status.total_test_cases
        total_python_tests += status.python_tests

        # Status icon
        if status.status == "READY":
            icon = "✅"
        elif status.status == "IN_PROGRESS":
            icon = "🟡"
        else:
            icon = "⏳"

        # Print UC summary
        print(f"\n{icon} {uc}: {status.python_tests}/{status.total_test_cases} ({status.percentage:.1f}%)")
        print(f"   Статус: {status.status}")

        if status.python_file:
            print(f"   Файл: {status.python_file}")

        if status.migration_date:
            print(f"   Дата миграции: {status.migration_date}")

        # Detailed view
        if detailed:
            print(f"   Тест-кейсы ({status.total_test_cases}):")
            for tc in status.test_cases[:10]:  # Show first 10
                print(f"      - {tc}")
            if status.total_test_cases > 10:
                print(f"      ... и ещё {status.total_test_cases - 10}")

            print(f"   Python-тесты ({status.python_tests}):")
            for test in status.test_names[:10]:  # Show first 10
                print(f"      - {test}")
            if status.python_tests > 10:
                print(f"      ... и ещё {status.python_tests - 10}")

    # Overall summary
    total_percentage = (total_python_tests / total_test_cases * 100) if total_test_cases > 0 else 0

    print("\n" + "=" * 80)
    print(f"📈 ОБЩИЙ ПРОГРЕСС: {total_python_tests}/{total_test_cases} ({total_percentage:.1f}%)")

    # Count by status
    ready_count = sum(1 for s in uc_status.values() if s.status == "READY")
    in_progress_count = sum(1 for s in uc_status.values() if s.status == "IN_PROGRESS")
    todo_count = sum(1 for s in uc_status.values() if s.status == "TODO")

    print(f"✅ Готово: {ready_count} UC")
    print(f"🟡 В процессе: {in_progress_count} UC")
    print(f"⏳ Ожидает: {todo_count} UC")
    print("=" * 80)


def generate_json_report(uc_status: dict[str, UCStatus]) -> dict[str, Any]:
    """Generate JSON report."""
    total_test_cases = sum(s.total_test_cases for s in uc_status.values())
    total_python_tests = sum(s.python_tests for s in uc_status.values())

    return {
        "summary": {
            "total_test_cases": total_test_cases,
            "total_python_tests": total_python_tests,
            "percentage": round((total_python_tests / total_test_cases * 100) if total_test_cases > 0 else 0, 2),
            "ready_count": sum(1 for s in uc_status.values() if s.status == "READY"),
            "in_progress_count": sum(1 for s in uc_status.values() if s.status == "IN_PROGRESS"),
            "todo_count": sum(1 for s in uc_status.values() if s.status == "TODO"),
        },
        "use_cases": {
            uc: {
                "total_test_cases": status.total_test_cases,
                "python_tests": status.python_tests,
                "percentage": round(status.percentage, 2),
                "status": status.status,
                "python_file": status.python_file,
                "migration_date": status.migration_date,
                "test_cases": status.test_cases,
                "test_names": status.test_names,
            }
            for uc, status in uc_status.items()
        },
        "generated_at": datetime.now(UTC).isoformat(),
    }


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Статус миграции Use Cases на Python-фреймворк",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры использования:
    # Общий статус
    python migration_status.py

    # Детальный отчёт
    python migration_status.py --detailed

    # Только мигрированные UC
    python migration_status.py --migrated-only

    # JSON вывод
    python migration_status.py --json
        """,
    )

    parser.add_argument(
        "--detailed",
        action="store_true",
        help="Показать детальную информацию по каждому UC",
    )

    parser.add_argument(
        "--json",
        action="store_true",
        help="Вывод в JSON формате",
    )

    parser.add_argument(
        "--migrated-only",
        action="store_true",
        help="Показать только мигрированные UC",
    )

    parser.add_argument(
        "--report",
        action="store_true",
        help="Сгенерировать отчёт в .reports/migration_status.json",
    )

    args = parser.parse_args()

    print("🔄 Статус миграции Use Cases")
    print("=" * 60)

    # Paths
    project_root = Path(__file__).parent.parent.parent
    docs_dir = project_root / "docs"
    tests_dir = project_root / "tests"

    # Find test cases
    print("\n📁 Поиск тест-кейсов...")
    test_cases = find_test_cases(docs_dir)
    uc_count = len(test_cases)
    tc_count = sum(len(tcs) for tcs in test_cases.values())
    print(f"   Найдено UC: {uc_count}, тест-кейсов: {tc_count}")

    # Find Python tests
    print("\n🐍 Поиск Python-тестов...")
    python_tests = find_python_tests(tests_dir)
    py_count = sum(len(tests) for tests in python_tests.values())
    print(f"   Найдено Python-тестов: {py_count} в {len(python_tests)} UC")

    # Get migration status
    print("\n📊 Анализ статуса миграции...")
    uc_status = get_migration_status(test_cases, python_tests)

    # Output
    if args.json:
        report = generate_json_report(uc_status)
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print_status_report(uc_status, args.detailed, args.migrated_only)

    # Save report
    if args.report:
        report_path = project_root / ".reports" / "migration_status.json"
        report_path.parent.mkdir(exist_ok=True)

        report = generate_json_report(uc_status)
        with report_path.open("w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        print(f"\n💾 Отчёт сохранён: {report_path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
