#!/usr/bin/env python3
"""
Запуск всех тестов REST API.
Использует индекс-коллекцию для запуска всех 21 Use Case.
"""

import subprocess
import sys
from pathlib import Path
from datetime import datetime


def run_all_rest_tests():
    """Запуск всех REST API тестов через Newman"""
    
    base_dir = Path(__file__).parent.parent.parent
    collection_file = base_dir / "postman" / "collections" / "rest-api" / "_INDEX.postman_collection.json"
    env_file = base_dir / "postman" / "environments" / "AUSN_Full_Test_Environment.postman_environment.json"
    reports_dir = base_dir / ".reports"
    
    # Проверка существования файлов
    if not collection_file.exists():
        print(f"❌ Коллекция не найдена: {collection_file}")
        return False
    
    if not env_file.exists():
        print(f"❌ Файл окружения не найден: {env_file}")
        return False
    
    # Создаём директорию для отчётов
    reports_dir.mkdir(exist_ok=True)
    
    # Формируем имя файла отчёта с датой
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    report_file = reports_dir / f"rest_api_test_results_{timestamp}.json"
    cli_report_file = reports_dir / f"rest_api_test_results_{timestamp}.txt"
    
    print("=" * 60)
    print("🚀 Запуск всех тестов REST API")
    print("=" * 60)
    print(f"📁 Коллекция: {collection_file}")
    print(f"📁 Окружение: {env_file}")
    print(f"📁 Отчёт: {report_file}")
    print()
    
    # Формируем команду Newman
    cmd = [
        "newman", "run", str(collection_file),
        "--environment", str(env_file),
        "--reporters", "cli,json",
        "--reporter-json-export", str(report_file),
        "--verbose"
    ]
    
    print(f"📝 Команда: {' '.join(cmd)}")
    print()
    print("-" * 60)
    
    try:
        # Запускаем Newman
        result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8')
        
        # Выводим результат
        print(result.stdout)
        if result.stderr:
            print(result.stderr, file=sys.stderr)
        
        print("-" * 60)
        
        if result.returncode == 0:
            print("\n✅ Все тесты пройдены!")
        else:
            print(f"\n⚠️ Тесты завершены с кодом: {result.returncode}")
        
        return result.returncode == 0
        
    except FileNotFoundError:
        print("\n❌ Newman не найден. Установите: npm install -g newman")
        return False
    except Exception as e:
        print(f"\n❌ Ошибка при запуске: {e}")
        return False


if __name__ == '__main__':
    success = run_all_rest_tests()
    sys.exit(0 if success else 1)
