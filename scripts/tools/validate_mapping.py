#!/usr/bin/env python3
"""
Валидация маппинга тест-кейсов и Python-тестов.

Проверяет синхронизацию между:
1. Тест-кейсами (docs/test-cases/)
2. Python-тестами (tests/api/, tests/kafka/, tests/tooling/)
3. Документацией (docs/test-cases/MAPPING.md)

Использование:
    python scripts/tools/validate_mapping.py

    # Проверка конкретного UC
    python scripts/tools/validate_mapping.py --uc UC-01

    # Проверка с отчётом
    python scripts/tools/validate_mapping.py --report
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import TypedDict


class ValidationResult(TypedDict):
    status: str  # 'PASS', 'FAIL', 'WARNING'
    message: str
    details: list[str]


class TestMapping:
    """Представление маппинга тест-кейса."""

    def __init__(self, tc_file: str, uc: str, endpoint: str, method: str):
        self.tc_file = tc_file
        self.uc = uc
        self.endpoint = endpoint
        self.method = method
        self.python_test: str | None = None
        self.allure_feature: str | None = None
        self.allure_severity: str | None = None


def find_test_cases(docs_dir: Path) -> list[Path]:
    """Найти все файлы тест-кейсов."""
    return list(docs_dir.glob("test-cases/UC-*/TC-*.md"))


def parse_test_case(file_path: Path) -> TestMapping | None:
    """
    Распарсить тест-кейс и извлечь метаданные.

    Пример извлечения:
    **API Endpoint:** `GET /api/v1/operation`
    """
    try:
        content = file_path.read_text(encoding="utf-8")
    except Exception as e:
        print(f"⚠️  Ошибка чтения {file_path}: {e}")
        return None

    # Извлечь UC из имени файла или содержания
    uc_match = re.search(r"UC-(\d+)", file_path.name)
    uc = f"UC-{uc_match.group(1)}" if uc_match else "UNKNOWN"

    # Извлечь API Endpoint
    endpoint_match = re.search(
        r"\*\*API Endpoint:\*\*\s*`?(GET|POST|PUT|DELETE|PATCH)\s+(/[^\s`]+)`?",
        content,
        re.IGNORECASE,
    )

    if not endpoint_match:
        return None

    method = endpoint_match.group(1).upper()
    endpoint = endpoint_match.group(2)

    return TestMapping(
        tc_file=str(file_path),
        uc=uc,
        endpoint=endpoint,
        method=method,
    )


def find_python_tests(tests_dir: Path) -> dict[str, dict]:
    """
    Найти все Python-тесты и извлечь Allure-аннотации.

    Возвращает dict:
    {
        "test_name": {
            "file": "tests/api/test_uc01_dashboard.py",
            "allure_feature": "UC-1 Dashboard",
            "allure_severity": "CRITICAL",
            "endpoint": "/api/v1/operation",
            "method": "GET"
        }
    }
    """
    python_tests = {}

    if not tests_dir.exists():
        print(f"⚠️  Директория тестов не найдена: {tests_dir}")
        return python_tests

    for py_file in tests_dir.glob("**/test_*.py"):
        try:
            content = py_file.read_text(encoding="utf-8")

            # Найти функции тестов
            test_funcs = re.finditer(r"def (test_[^(]+)\(", content)

            for match in test_funcs:
                test_name = match.group(1)
                start_pos = match.start()

                # Найти контекст вокруг функции (±500 символов)
                context_start = max(0, start_pos - 500)
                context_end = min(len(content), start_pos + 500)
                context = content[context_start:context_end]

                # Извлечь Allure-аннотации
                allure_feature = re.search(
                    r'@allure\.feature\(["\']([^"\']+)["\']\)',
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

                # Извлечь endpoint из docstring или тела функции
                endpoint_match = re.search(
                    r'(GET|POST|PUT|DELETE|PATCH)\s+["\'](/[^"\']+)["\']',
                    context,
                    re.IGNORECASE,
                )

                python_tests[test_name] = {
                    "file": str(py_file),
                    "allure_feature": allure_feature.group(1) if allure_feature else None,
                    "allure_severity": allure_severity.group(1) if allure_severity else None,
                    "allure_title": allure_title.group(1) if allure_title else None,
                    "endpoint": endpoint_match.group(2) if endpoint_match else None,
                    "method": endpoint_match.group(1).upper() if endpoint_match else None,
                }

        except Exception as e:
            print(f"⚠️  Ошибка чтения {py_file}: {e}")

    return python_tests


def validate_mapping(
    test_cases: list[TestMapping],
    python_tests: dict[str, dict],
) -> list[ValidationResult]:
    """
    Проверить маппинг между тест-кейсами и Python-тестами.

    Критерии:
    1. У каждого тест-кейса есть Python-тест
    2. Endpoint совпадает
    3. Allure-аннотации присутствуют
    """
    results = []

    for tc in test_cases:
        # Поиск соответствующего Python-теста
        # Ищем по названию: TC-UC-01_01 → test_tc_uc_01_01
        tc_name = Path(tc.tc_file).stem  # TC-UC-01_01
        expected_test_name = f"test_{tc_name.lower()}"

        if expected_test_name not in python_tests:
            results.append(
                {
                    "status": "FAIL",
                    "message": f"Нет Python-теста для {tc.tc_file}",
                    "details": [
                        f"Ожидаемое имя теста: {expected_test_name}",
                        f"UC: {tc.uc}",
                        f"Endpoint: {tc.method} {tc.endpoint}",
                    ],
                },
            )
            continue

        py_test = python_tests[expected_test_name]

        # Проверка Allure-аннотаций
        if not py_test.get("allure_feature"):
            results.append(
                {
                    "status": "WARNING",
                    "message": f"Отсутствует @allure.feature в {py_test['file']}",
                    "details": [
                        f"Тест: {expected_test_name}",
                        f'Добавьте: @allure.feature("{tc.uc}")',
                    ],
                },
            )

        if not py_test.get("allure_severity"):
            results.append(
                {
                    "status": "WARNING",
                    "message": f"Отсутствует @allure.severity в {py_test['file']}",
                    "details": [
                        f"Тест: {expected_test_name}",
                        "Добавьте: @allure.severity(allure.severity_level.CRITICAL)",
                    ],
                },
            )

        # Проверка совпадения endpoint
        if py_test.get("endpoint") and py_test["endpoint"] != tc.endpoint:
            results.append(
                {
                    "status": "FAIL",
                    "message": f"Несовпадение endpoint для {tc.tc_file}",
                    "details": [
                        f"В тест-кейсе: {tc.endpoint}",
                        f"В Python-тесте: {py_test['endpoint']}",
                    ],
                },
            )

        # Проверка совпадения метода
        if py_test.get("method") and py_test["method"] != tc.method:
            results.append(
                {
                    "status": "FAIL",
                    "message": f"Несовпадение метода для {tc.tc_file}",
                    "details": [
                        f"В тест-кейсе: {tc.method}",
                        f"В Python-тесте: {py_test['method']}",
                    ],
                },
            )

        # Если все проверки пройдены
        if not any(r["status"] in ["FAIL", "WARNING"] for r in results if tc.tc_file in r.get("message", "")):
            results.append(
                {
                    "status": "PASS",
                    "message": f"{tc.tc_file} → {py_test['file']}:{expected_test_name}",
                    "details": [
                        f"Endpoint: {tc.method} {tc.endpoint}",
                        f"Allure: {py_test.get('allure_feature', 'N/A')}",
                    ],
                },
            )

    return results


def check_mapping_file(mapping_path: Path) -> list[ValidationResult]:
    """Проверить актуальность MAPPING.md."""
    results = []

    if not mapping_path.exists():
        results.append(
            {
                "status": "FAIL",
                "message": "Файл MAPPING.md не найден",
                "details": ["Создайте файл docs/test-cases/MAPPING.md"],
            },
        )
        return results

    content = mapping_path.read_text(encoding="utf-8")

    # Проверка наличия всех UC
    uc_pattern = r"## UC-(\d+)"
    uc_matches = re.findall(uc_pattern, content)

    if len(uc_matches) < 20:
        results.append(
            {
                "status": "WARNING",
                "message": "MAPPING.md содержит менее 20 UC",
                "details": [
                    f"Найдено UC: {len(uc_matches)}",
                    "Ожидаемое количество: ≥22",
                ],
            },
        )

    return results


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="Validate mapping between test cases and Python tests",
    )
    parser.add_argument("--uc", type=str, help="Filter by UC identifier, for example UC-01")
    parser.add_argument("--report", action="store_true", help="Write report to file")
    parser.add_argument("--json", action="store_true", help="Print result as JSON")
    return parser.parse_args()


def collect_validation_results(
    docs_dir: Path,
    tests_dir: Path,
    mapping_file: Path,
    uc_filter: str | None,
) -> list[ValidationResult]:
    """Collect mapping validation results."""
    print("\n[INFO] Searching test cases...")
    tc_files = find_test_cases(docs_dir)
    if uc_filter:
        tc_files = [file for file in tc_files if uc_filter.upper() in file.name]
    print(f"   Found test cases: {len(tc_files)}")

    print("\n[INFO] Parsing test cases...")
    test_cases = [mapping for tc_file in tc_files if (mapping := parse_test_case(tc_file))]
    print(f"   Parsed test cases: {len(test_cases)}")

    print("\n[INFO] Searching Python tests...")
    python_tests = find_python_tests(tests_dir)
    print(f"   Found Python tests: {len(python_tests)}")

    print("\n[INFO] Validating mapping...")
    results = validate_mapping(test_cases, python_tests)

    print("\n[INFO] Checking MAPPING.md...")
    results.extend(check_mapping_file(mapping_file))
    return results


def summarize_results(results: list[ValidationResult]) -> tuple[int, int, int]:
    """Return PASS/FAIL/WARNING summary."""
    pass_count = sum(1 for result in results if result["status"] == "PASS")
    fail_count = sum(1 for result in results if result["status"] == "FAIL")
    warn_count = sum(1 for result in results if result["status"] == "WARNING")
    return pass_count, fail_count, warn_count


def print_validation_results(results: list[ValidationResult], *, as_json: bool) -> tuple[int, int, int]:
    """Print mapping validation results."""
    print("\n" + "=" * 60)
    print("[INFO] Results")
    print("=" * 60)
    pass_count, fail_count, warn_count = summarize_results(results)

    if as_json:
        output = {
            "summary": {"total": len(results), "pass": pass_count, "fail": fail_count, "warning": warn_count},
            "results": results,
        }
        print(json.dumps(output, indent=2, ensure_ascii=False))
        return pass_count, fail_count, warn_count

    for result in results:
        status_marker = "[OK]" if result["status"] == "PASS" else "[FAIL]" if result["status"] == "FAIL" else "[WARN]"
        print(f"\n{status_marker} {result['status']}: {result['message']}")
        for detail in result["details"]:
            print(f"   - {detail}")

    print("\n" + "=" * 60)
    print("[TOTAL] Summary")
    print("=" * 60)
    print(f"[OK] PASS: {pass_count}")
    print(f"[FAIL] FAIL: {fail_count}")
    print(f"[WARN] WARNING: {warn_count}")
    print(f"[TOTAL] TOTAL: {len(results)}")
    return pass_count, fail_count, warn_count


def write_validation_report(project_root: Path, results: list[ValidationResult], summary: tuple[int, int, int]) -> None:
    """Create validation_report.json."""
    pass_count, fail_count, warn_count = summary
    report_path = project_root / ".reports" / "validation_report.json"
    report_path.parent.mkdir(exist_ok=True)
    report = {
        "timestamp": str(Path.ctime(report_path)),
        "summary": {"total": len(results), "pass": pass_count, "fail": fail_count, "warning": warn_count},
        "results": results,
    }
    with report_path.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"\n[INFO] Report saved: {report_path}")


def main() -> int:
    args = parse_args()
    project_root = Path(__file__).parent.parent.parent
    docs_dir = project_root / "docs"
    tests_dir = project_root / "tests"
    mapping_file = docs_dir / "test-cases" / "MAPPING.md"

    print("[TOTAL] Validate mapping between test cases and Python tests")
    print("=" * 60)
    results = collect_validation_results(docs_dir, tests_dir, mapping_file, args.uc)
    summary = print_validation_results(results, as_json=args.json)
    if args.report:
        write_validation_report(project_root, results, summary)

    if summary[1] > 0:
        print("\n[FAIL] Validation failed!")
        return 1
    print("\n[OK] Validation passed!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
