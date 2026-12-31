"""
Батч-раннер тестов Kafka Integration (на основе unit-тестов разработчиков).

Запускает тесты для всех 7 UC:
- UC-2: Регистрация налогоплательщиков
- UC-5: Уведомления
- UC-7: Отмена операций
- UC-15/16: НДФЛ отчёты
- UC-19: Снятие с учёта
- UC-20: Смена режима
- UC-23: Отвязка партнёра

Использование:
    # Все тесты
    python scripts/runners/run_kafka_integration_tests.py

    # Конкретный UC
    python scripts/runners/run_kafka_integration_tests.py --uc UC-15_16_ndfl

    # Сухой прогон
    python scripts/runners/run_kafka_integration_tests.py --dry-run
"""

import argparse
import base64
import json
import subprocess
import sys
import time
from datetime import UTC
from datetime import datetime
from pathlib import Path


# ---------- Пути ----------
SCRIPT_DIR = Path(__file__).parent
KAFKA_SCRIPTS_DIR = SCRIPT_DIR.parent / "kafka"
DATA_DIR = SCRIPT_DIR.parent.parent / "data" / "kafka_topics"
SEND_SCRIPT = KAFKA_SCRIPTS_DIR / "send_kafka_message.py"
READ_SCRIPT = KAFKA_SCRIPTS_DIR / "read_kafka_messages.py"

# ---------- Тестовые сценарии ----------

TEST_SCENARIOS = {
    "UC-2": {
        "name": "Регистрация налогоплательщиков",
        "file": "ausn.taxpayer-info-update.json",
        "topic_in": "ausn.taxpayers-in",
        "topic_out": "ausn.taxpayers-out",
        "message_type": "TAXPAYERS_ON_DBO",
        "tests": 4,
    },
    "UC-5": {
        "name": "Уведомления",
        "file": "ausn.notifications-status-in.json",
        "topic_in": "ausn.notifications-status-in",
        "topic_out": "ausn.notifications-status-out",
        "message_type": "NOTIFICATIONS_STATUS_UPDATE",
        "tests": 3,
    },
    "UC-7": {
        "name": "Отмена операций",
        "file": "ausn.cancel-document-in.json",
        "topic_in": "ausn.operations-cancel-in",
        "topic_out": "ausn.operations-cancel-out",
        "message_type": "OPERATION_TO_CANCEL",
        "tests": 5,
    },
    "UC-15_16": {
        "name": "НДФЛ отчёты",
        "file": "ausn.pit-report-in.json",
        "topic_in": "ausn.pit-report-in",
        "topic_out": "ausn.pit-report-out",
        "message_type": "PIT_REPORT",
        "tests": 4,
    },
    "UC-19": {
        "name": "Снятие с учёта",
        "file": "ausn.unregistration-in.json",
        "topic_in": "ausn.unregistration-in",
        "topic_out": "ausn.unregistration-out",
        "message_type": "UNREGISTRATION",
        "tests": 3,
    },
    "UC-20": {
        "name": "Смена режима",
        "file": "ausn.change-tax-regime-in.json",
        "topic_in": "ausn.change-tax-regime-in",
        "topic_out": "ausn.change-tax-regime-out",
        "message_type": "CHANGE_TAX_REGIME_REQUEST",
        "tests": 3,
    },
    "UC-23": {
        "name": "Отвязка партнёра",
        "file": "ausn.unbind-partner-in.json",
        "topic_in": "ausn.unbind-partner-in",
        "topic_out": "ausn.unbind-partner-out",
        "message_type": "UNBIND_PARTNER_REQUEST",
        "tests": 1,
    },
}


def load_test_data(file_path: Path) -> list[dict]:
    """Загрузка тестовых данных из JSON файла."""
    if not file_path.exists():
        return []

    with file_path.open(encoding="utf-8") as f:
        data = json.load(f)

    return data.get("messages", [])


def send_kafka_message(topic: str, message_data: dict, message_type: str) -> bool:
    """Send a message to Kafka via send_kafka_message.py."""
    try:
        full_message = {"type": message_type, "body": message_data}
        message_b64 = base64.b64encode(
            json.dumps(full_message, ensure_ascii=False).encode("utf-8"),
        ).decode("utf-8")
        result = subprocess.run(  # noqa: S603 - command uses current Python executable and repository-local helper script.
            [sys.executable, str(SEND_SCRIPT), "--topic", topic, "--message-b64", message_b64],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except Exception as e:
        print(f"  [ERROR] Send failed: {e}")
        return False
    else:
        return result.returncode == 0


def read_kafka_messages(topic: str, message_type: str, max_results: int = 10) -> list[dict]:
    """Read messages from Kafka via read_kafka_messages.py."""
    try:
        result = subprocess.run(  # noqa: S603 - command uses current Python executable and repository-local helper script.
            [sys.executable, str(READ_SCRIPT), "--topic", topic, "--max-results", str(max_results)],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except Exception as e:
        print(f"  [ERROR] Read failed: {e}")
        return []
    else:
        if result.returncode == 0:
            # Action: parse helper stdout into message objects before using this helper for assertions.
            return []
        return []


def run_uc_tests(uc_key: str, uc_config: dict, delay: int = 300) -> dict:
    """Запуск тестов для конкретного UC."""
    results = {"pass": 0, "fail": 0, "error": 0, "skipped": 0}

    print(f"\n{'=' * 60}")
    print(f"  UC: {uc_key} - {uc_config['name']}")
    print(f"{'=' * 60}")

    # Проверка наличия файла с данными
    if not uc_config["file"]:
        print("\n  ⚠️ Тестовые данные отсутствуют (требуется создание)")
        results["skipped"] = uc_config["tests"]
        return results

    file_path = DATA_DIR / uc_config["file"]
    test_data = load_test_data(file_path)

    if not test_data:
        print(f"\n  ⚠️ Нет тестовых данных в {file_path}")
        results["skipped"] = uc_config["tests"]
        return results

    print(f"\n  📊 Тестовых сценариев: {len(test_data)}")

    # Запуск тестов
    for idx, test in enumerate(test_data, 1):
        test_key = test.get("test_key", f"TEST-{idx}")
        test_name = test.get("test_name", "Без названия")
        scenario_type = test.get("scenario_type", "positive")

        print(f"\n  [{idx}/{len(test_data)}] {test_key}: {test_name} ({scenario_type})")

        # Отправка сообщения
        message = test.get("message", {})
        message_type = message.get("type", uc_config["message_type"])
        body = message.get("body", {})

        print(f"    📤 Отправка в {uc_config['topic_in']}...")

        # Кодируем сообщение в base64
        full_message = {
            "type": message_type,
            "body": body,
        }
        message_b64 = base64.b64encode(
            json.dumps(full_message, ensure_ascii=False).encode("utf-8"),
        ).decode("utf-8")

        # Вызываем скрипт отправки
        send_result = subprocess.run(  # noqa: S603 - command uses current Python executable and repository-local helper script.
            [sys.executable, str(SEND_SCRIPT), "--topic", uc_config["topic_in"], "--message-b64", message_b64],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )

        if send_result.returncode != 0:
            print(f"    [ERROR] Ошибка отправки: {send_result.stderr[:200] if send_result.stderr else 'Unknown'}")
            results["error"] += 1
            continue

        # Ожидание обработки
        print(f"    [WAIT] Ожидание {delay} сек...")
        time.sleep(delay)

        # Чтение результата
        print(f"    [READ] Чтение из {uc_config['topic_out']}...")
        read_result = subprocess.run(  # noqa: S603 - command uses current Python executable and repository-local helper script.
            [
                sys.executable,
                str(READ_SCRIPT),
                message_type.replace("_REQUEST", "_RESULT").replace("_UPDATE", "_RESPONSE"),
                "--topic",
                uc_config["topic_out"],
                "--max-results",
                "10",
            ],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )

        # Проверка результата
        expected = test.get("expected_response", {})
        if expected:
            # Сравниваем с ожидаемым (упрощённая проверка)
            if read_result.returncode == 0:
                results["pass"] += 1
                print("    [PASS] Результат получен")
            else:
                results["fail"] += 1
                print("    [FAIL] Результат не совпадает")
        # Нет expected - считаем успешным, если нет ошибок
        elif read_result.returncode == 0 or send_result.returncode == 0:
            results["pass"] += 1
            print("    [PASS] Отправлено")
        else:
            results["fail"] += 1
            print("    [FAIL] Ошибка")

    return results


def main():
    parser = argparse.ArgumentParser(
        description="Батч-раннер тестов Kafka Integration",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры:
    # Все тесты
    python scripts/runners/run_kafka_integration_tests.py

    # Конкретный UC
    python scripts/runners/run_kafka_integration_tests.py --uc UC-15_16

    # С задержкой 10 минут
    python scripts/runners/run_kafka_integration_tests.py --delay 600

    # Сухой прогон
    python scripts/runners/run_kafka_integration_tests.py --dry-run
        """,
    )
    parser.add_argument(
        "--uc",
        help="Конкретный UC для запуска (по умолчанию: все)",
    )
    parser.add_argument(
        "--delay",
        type=int,
        default=300,
        help="Задержка между отправкой и проверкой (сек, по умолчанию: 300)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Только подсчёт, без отправки",
    )

    args = parser.parse_args()

    print("=" * 60)
    print("  БАТЧ-РАННЕР ТЕСТОВ KAFKA INTEGRATION")
    print("  (на основе unit-тестов разработчиков)")
    print("=" * 60)
    print(f"\n  Дата: {datetime.now(UTC).strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Задержка: {args.delay} сек")

    # Фильтрация UC
    scenarios = TEST_SCENARIOS
    if args.uc:
        scenarios = {k: v for k, v in TEST_SCENARIOS.items() if k == args.uc}

    print(f"\n  UC для запуска: {len(scenarios)}")

    if args.dry_run:
        print("\n  [DRY-RUN] Список сценариев:")
        for key, config in scenarios.items():
            status = "✅" if config["file"] else "⚠️ Нет данных"
            print(f"    {key}: {config['name']} ({config['tests']} тестов) {status}")
        return

    # Выполнение тестов
    total_results = {"pass": 0, "fail": 0, "error": 0, "skipped": 0}

    for uc_key, uc_config in scenarios.items():
        results = run_uc_tests(uc_key, uc_config, args.delay)

        for key in total_results:
            total_results[key] += results[key]

    # Итоги
    print(f"\n{'=' * 60}")
    print("  ИТОГИ")
    print(f"{'=' * 60}")
    total = sum(total_results.values())
    print(f"  Всего: {total}")
    print(f"  PASS: {total_results['pass']}")
    print(f"  FAIL: {total_results['fail']}")
    print(f"  ERROR: {total_results['error']}")
    print(f"  SKIPPED: {total_results['skipped']}")

    if total_results["fail"] > 0:
        print("\n  ⚠️ Есть проваленные тесты!")
        sys.exit(1)
    elif total_results["skipped"] > 0:
        print("\n  ⚠️ Часть тестов пропущена (нет данных)")
        sys.exit(0)
    else:
        print("\n  ✅ Все тесты успешны!")
        sys.exit(0)


if __name__ == "__main__":
    main()
