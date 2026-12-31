#!/usr/bin/env python3
"""
Генерация Allure-отчёта для Python-тестов.

Использование:
    # Сгенерировать отчёт из результатов
    python scripts/tools/generate_allure_report.py

    # Сгенерировать и открыть в браузере
    python scripts/tools/generate_allure_report.py --open

    # Очистить старые результаты перед генерацией
    python scripts/tools/generate_allure_report.py --clean

    # Указать кастомную директорию
    python scripts/tools/generate_allure_report.py --results-dir .reports/allure-results --report-dir .reports/allure-report
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


def require_allure() -> str | None:
    """Return absolute Allure executable path if available."""
    return shutil.which("allure")


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Генерация Allure-отчёта для Python-тестов",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры использования:
    # Сгенерировать отчёт
    python generate_allure_report.py

    # Сгенерировать и открыть
    python generate_allure_report.py --open

    # С очисткой старых результатов
    python generate_allure_report.py --clean
        """,
    )

    parser.add_argument(
        "--results-dir",
        type=str,
        default=".reports/allure-results",
        help="Директория с результатами Allure (по умолчанию: .reports/allure-results)",
    )

    parser.add_argument(
        "--report-dir",
        type=str,
        default=".reports/allure-report",
        help="Директория для отчёта (по умолчанию: .reports/allure-report)",
    )

    parser.add_argument(
        "--open",
        action="store_true",
        help="Открыть отчёт в браузере после генерации",
    )

    parser.add_argument(
        "--clean",
        action="store_true",
        help="Очистить старые результаты перед генерацией",
    )

    parser.add_argument(
        "--serve",
        action="store_true",
        help="Запустить временный сервер для просмотра отчёта (auto-close)",
    )

    return parser.parse_args()


def check_allure_installed() -> bool:
    """Check if allure command is available."""
    allure = require_allure()
    if allure is None:
        return False
    try:
        subprocess.run(  # noqa: S603 - executable is resolved through PATH and arguments are constant.
            [allure, "--version"],
            capture_output=True,
            check=True,
        )
    except subprocess.CalledProcessError:
        return False
    else:
        return True


def clean_directory(path: Path) -> None:
    """Clean directory contents."""
    if path.exists():
        shutil.rmtree(path)
        print(f"🧹 Очищена директория: {path}")


def generate_report(results_dir: Path, report_dir: Path, clean: bool = False) -> bool:
    """
    Generate Allure report.

    Args:
        results_dir: Directory with allure-results.
        report_dir: Directory for generated report.
        clean: Clean old results before generation.

    Returns:
        True if successful.
    """
    # Check results directory
    if not results_dir.exists():
        print(f"❌ Директория результатов не найдена: {results_dir}")
        print("   Запустите тесты с --alluredir=.reports/allure-results")
        return False

    # Check if there are any result files
    result_files = list(results_dir.glob("*.json")) + list(results_dir.glob("*.xml"))
    if not result_files:
        print(f"⚠️  Директория {results_dir} пуста")
        print("   Запустите тесты для создания результатов")
        return False

    print(f"📊 Найдено результатов: {len(result_files)}")

    # Clean if requested
    if clean:
        clean_directory(report_dir)

    # Create report directory
    report_dir.mkdir(parents=True, exist_ok=True)

    # Generate report
    print("📝 Генерация отчёта...")
    print(f"   Результаты: {results_dir}")
    print(f"   Отчёт: {report_dir}")

    allure = require_allure()
    if allure is None:
        print("Allure CLI not found")
        return False

    command = [allure, "generate", str(results_dir), "-o", str(report_dir)]
    if clean:
        command.append("--clean")

    try:
        subprocess.run(  # noqa: S603 - executable is resolved through PATH and arguments are controlled.
            command,
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as e:
        print(f"[ERROR] Report generation failed: {e}")
        if e.stderr:
            print(f"   {e.stderr}")
        return False
    else:
        print(f"[OK] Report generated: {report_dir}")
        return True


def open_report(report_dir: Path) -> None:
    """Open report in browser."""
    print("🌐 Открытие отчёта в браузере...")

    allure = require_allure()
    if allure is None:
        print("Allure CLI not found")
        return

    try:
        subprocess.run(  # noqa: S603 - executable is resolved through PATH and arguments are controlled.
            [allure, "open", str(report_dir)],
            check=True,
        )
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка открытия отчёта: {e}")


def serve_report(results_dir: Path) -> None:
    """Serve report with auto-close."""
    print("🌐 Запуск временного сервера для отчёта...")
    print(f"   Результаты: {results_dir}")
    print("   Нажмите Ctrl+C для остановки")

    allure = require_allure()
    if allure is None:
        print("Allure CLI not found")
        return

    try:
        subprocess.run(  # noqa: S603 - executable is resolved through PATH and arguments are controlled.
            [allure, "serve", str(results_dir)],
            check=True,
        )
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка запуска сервера: {e}")
    except KeyboardInterrupt:
        print("\n⏹️  Сервер остановлен")


def main() -> int:
    """Main entry point."""
    args = parse_args()

    print("🎯 Allure Report Generator")
    print("=" * 60)

    # Check allure installation
    if not check_allure_installed():
        print("❌ Allure CLI не найден!")
        print("   Установите allure:")
        print("   - macOS: brew install allure")
        print("   - Linux: sudo apt install allure")
        print("   - Windows: choco install allure")
        print("   - Или через npm: npm install -g allure-commandline")
        return 1

    # Get paths
    project_root = Path(__file__).parent.parent.parent
    results_dir = project_root / args.results_dir
    report_dir = project_root / args.report_dir

    # Serve mode
    if args.serve:
        serve_report(results_dir)
        return 0

    # Generate report
    success = generate_report(results_dir, report_dir, args.clean)

    if not success:
        return 1

    # Open in browser
    if args.open:
        open_report(report_dir)

    print("=" * 60)
    print("✅ Готово!")
    print(f"📁 Отчёт: {report_dir}")
    print("🌐 Для открытия: allure open .reports/allure-report")

    return 0


if __name__ == "__main__":
    sys.exit(main())
