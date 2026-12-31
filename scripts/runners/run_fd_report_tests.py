"""
Батч-раннер тестов ККТ Детализации.

Читает тестовые сценарии из JSON-файла, отправляет FD_REQUEST в Kafka,
ждёт обработки и проверяет результат.

Использование:
    # Все тесты
    python run_fd_report_tests.py

    # Конкретные сценарии
    python run_fd_report_tests.py --scenarios P01,N01,B01

    # С задержкой между отправкой и проверкой (секунды)
    python run_fd_report_tests.py --delay 300  # 5 минут

    # Сухой прогон (без отправки)
    python run_fd_report_tests.py --dry-run

Коды возврата:
    0 = все тесты PASS
    1 = есть FAIL
    2 = есть NOT_FOUND (Kafka не успел обработать)
"""

import argparse
import base64
import json
import subprocess
import sys
import time
from pathlib import Path

from send_kafka_message import send_kafka_message


# ---------- Пути ----------
SCRIPT_DIR = Path(__file__).parent
TEST_DATA_PATH = SCRIPT_DIR.parent.parent / "data" / "kafka_topics" / "ausn.fd-report-in.json"
VERIFY_SCRIPT = SCRIPT_DIR / "verify_fd_report_result.py"
SEND_SCRIPT = SCRIPT_DIR / "send_kafka_message.py"

# Импортируем утилиты


# ---------- Загрузка тестовых сценариев ----------


def load_test_scenarios(scenario_file: Path) -> list[dict]:
    """Загрузка сценариев из JSON-файла."""
    if not scenario_file.exists():
        print(f"  ОШИБКА: Файл {scenario_file} не найден")
        return []

    with scenario_file.open(encoding="utf-8") as f:
        data = json.load(f)

    return data.get("scenarios", [])


# ---------- Отправка FD_REQUEST в Kafka ----------


def send_fd_request(scenario: dict) -> dict | None:
    """
    Отправка FD_REQUEST в Kafka.

    Returns:
        dict с результатом или None при ошибке
    """
    request_data = scenario.get("request", {})
    request_id = request_data.get("id", f"test-{int(time.time() * 1000)}")

    message = {
        "id": request_id,
        "inn": request_data.get("inn", "900000000031"),
        "dateFrom": request_data.get("dateFrom", "2025-01-01"),
        "dateTo": request_data.get("dateTo", "2025-01-31"),
        "kktRegId": request_data.get("kktRegId", "0001234567891234"),
        "operationTaxbaseCode": request_data.get("operationTaxBaseCode"),
    }

    try:
        result = send_kafka_message(
            topic="ausn.fd-report-in",
            message_data=message,
            message_type="FD_REQUEST",
        )

        return {
            "request_id": request_id,
            "scenario_name": scenario.get("test_key", "UNKNOWN"),
            "expected": scenario.get("expected", {}),
            "send_result": result,
        }
    except Exception as e:
        print(f"  ОШИБКА отправки: {e}")
        return None


# ---------- Верификация результата ----------


def verify_fd_report(request_id: str, expected: dict, max_results: int = 50) -> int:
    """
    Запускает верификацию через verify_fd_report_result.py.

    Returns:
        exit code: 0=PASS, 1=FAIL, 2=NOT_FOUND
    """
    b64 = base64.b64encode(
        json.dumps(
            {
                "type": "FD_REPORT",
                "body": expected,
            },
        ).encode(),
    ).decode()

    # Controlled Python invocation: sys.executable and fixed verifier script/options.
    result = subprocess.run(  # noqa: S603
        [
            sys.executable,
            str(VERIFY_SCRIPT),
            "--expected-b64",
            b64,
            "--request-id",
            request_id,
            "--max-results",
            str(max_results),
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    # Выводим stdout скрипта
    if result.stdout:
        for line in result.stdout.strip().split("\n"):
            print(f"    {line}")

    return result.returncode


# ---------- Main ----------


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Batch runner for FD report tests",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--scenarios")
    parser.add_argument("--delay", type=int, default=300)
    parser.add_argument("--max-results", type=int, default=50)
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def print_header() -> None:
    print("=" * 60)
    print("  БАТЧ-РАННЕР ТЕСТОВ ККТ ДЕТАЛИЗАЦИИ")
    print("=" * 60)
    print()


def filter_scenarios(scenarios: list[dict], args: argparse.Namespace) -> list[dict]:
    if args.scenarios:
        scenario_ids = args.scenarios.split(",")
        return [scenario for scenario in scenarios if scenario.get("test_key") in scenario_ids]
    return scenarios


def print_dry_run(scenarios: list[dict]) -> None:
    print("  [DRY-RUN] Список сценариев:")
    for scenario in scenarios:
        print(f"    {scenario.get('test_key')}: {scenario.get('test_name')}")
    print(f"\n  Итого: {len(scenarios)} сценариев (dry-run, без отправки)")


def record_result(exit_code: int, test_key: str, results: dict[str, int], failed_tests: list[str]) -> None:
    if exit_code == 0:
        results["pass"] += 1
        print("  вњ… PASS")
    elif exit_code == 1:
        results["fail"] += 1
        failed_tests.append(f"{test_key} (FAIL)")
        print("  вќЊ FAIL")
    elif exit_code == 2:
        results["not_found"] += 1
        failed_tests.append(f"{test_key} (NOT_FOUND)")
        print("  [WARN] NOT_FOUND")
    else:
        results["error"] += 1
        failed_tests.append(f"{test_key} (ERROR)")
        print("  вќЊ ERROR")


def run_single_scenario(
    idx: int,
    scenario: dict,
    scenario_count: int,
    args: argparse.Namespace,
    results: dict[str, int],
    failed_tests: list[str],
) -> None:
    test_key = scenario.get("test_key", "UNKNOWN")
    test_name = scenario.get("test_name", "Без названия")

    print(f"\n{'=' * 60}")
    print(f"  ТЕСТ {idx}/{scenario_count}: {test_key} — {test_name}")
    print(f"{'=' * 60}")
    print(f"\n  [{test_key}] Отправка FD_REQUEST...")

    send_result = send_fd_request(scenario)
    if not send_result:
        print(f"  [{test_key}] ОШИБКА отправки")
        results["error"] += 1
        failed_tests.append(f"{test_key} (ERROR_SEND)")
        return

    print(f"  ✅ Отправлено: requestId = {send_result['request_id']}")
    print(f"\n  Ожидание {args.delay} сек...")
    print("  (ausn-core обрабатывает запрос в ФНС)")
    time.sleep(args.delay)

    print(f"\n  [{test_key}] Проверка результата...")
    exit_code = verify_fd_report(send_result["request_id"], send_result["expected"], args.max_results)
    record_result(exit_code, test_key, results, failed_tests)


def run_scenarios(scenarios: list[dict], args: argparse.Namespace) -> tuple[dict[str, int], list[str]]:
    results = {"pass": 0, "fail": 0, "not_found": 0, "error": 0}
    failed_tests = []
    for idx, scenario in enumerate(scenarios, 1):
        run_single_scenario(idx, scenario, len(scenarios), args, results, failed_tests)
    return results, failed_tests


def print_summary(results: dict[str, int], failed_tests: list[str]) -> None:
    print(f"\n{'=' * 60}")
    print("  ИТОГИ")
    print(f"{'=' * 60}")
    total = results["pass"] + results["fail"] + results["not_found"] + results["error"]
    print(f"  Всего: {total}")
    print(f"  PASS: {results['pass']}")
    print(f"  FAIL: {results['fail']}")
    print(f"  NOT_FOUND: {results['not_found']}")
    print(f"  ERROR: {results['error']}")
    if failed_tests:
        print("\n  Неуспешные тесты:")
        for failed_test in failed_tests:
            print(f"    - {failed_test}")


def exit_with_results(results: dict[str, int]) -> None:
    print()
    if results["fail"] > 0:
        print("  Завершение: FAIL (есть проваленные тесты)")
        sys.exit(1)
    if results["not_found"] > 0:
        print("  Завершение: NOT_FOUND (есть не найденные сообщения)")
        sys.exit(2)
    if results["error"] > 0:
        print("  Завершение: ERROR (есть ошибки)")
        sys.exit(1)
    print("  Завершение: PASS (все тесты успешны)")
    sys.exit(0)


def main() -> None:
    args = parse_args()
    print_header()
    print("Загрузка сценариев...")
    scenarios = load_test_scenarios(TEST_DATA_PATH)
    if not scenarios:
        print("  Нет сценариев для запуска.")
        return

    scenarios = filter_scenarios(scenarios, args)
    print(f"\n  Сценариев для запуска: {len(scenarios)}")
    if not scenarios:
        print(f"  ОШИБКА: Сценарии {args.scenarios} не найдены")
        return

    print(f"  Файл: {TEST_DATA_PATH}")
    print()
    if args.dry_run:
        print_dry_run(scenarios)
        return

    results, failed_tests = run_scenarios(scenarios, args)
    print_summary(results, failed_tests)
    exit_with_results(results)


if __name__ == "__main__":
    main()
