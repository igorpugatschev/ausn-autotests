#!/usr/bin/env python3
"""
Генератор pytest-тестов для категоризатора из извлечённых JSON-данных.

Создаёт pytest-файлы с parametrize для каждого правила категоризатора.

Использование:
    python scripts/generate_categorizer_pytest_tests.py

Структура вывода:
    tests/kafka/categorizer/
    ├── __init__.py
    ├── conftest.py                    # Уже существует
    ├── test_default_rule.py
    ├── test_acquiring.py
    ├── test_self_payout.py
    └── ...
"""

import sys
import traceback
from pathlib import Path


def generate_test_file_for_rule(
    rule_name: str,
    test_cases: list[tuple[str, Path]],
    output_dir: Path,
    data_dir: Path,
) -> Path:
    """
    Сгенерировать pytest-файл для одного правила.

    Args:
        rule_name: Имя правила (например, DEFAULT_RULE)
        test_cases: Список кортежей (case_id, json_path)
        output_dir: Директория для вывода
        data_dir: Директория с данными categorizer

    Returns:
        Путь к созданному файлу
    """
    # Разделяем тесты на позитивные и негативные
    positive_cases = [(cid, path) for cid, path in test_cases if cid.startswith(("P", "G"))]
    negative_cases = [(cid, path) for cid, path in test_cases if cid.startswith("N")]
    boundary_cases = [(cid, path) for cid, path in test_cases if cid.startswith("B")]
    special_cases = [(cid, path) for cid, path in test_cases if cid.startswith("S")]

    # Создаём имя файла
    file_name = f"test_{rule_name.lower()}.py"
    output_file = output_dir / file_name

    # Генерируем код теста
    test_code = f'''"""
Pytest-тесты для правила категоризатора: {rule_name}.

Автоматически сгенерировано из Postman-коллекций.
Количество тестов: {len(test_cases)}
- Позитивные: {len(positive_cases)}
- Негативные: {len(negative_cases)}
- Граничные: {len(boundary_cases)}
- Специальные: {len(special_cases)}

Запуск:
    pytest tests/kafka/categorizer/{file_name} -v
"""

import allure
import pytest
from pathlib import Path

from src.clients.kafka import KafkaCategorizerClient
from src.models.categorizer import OperationMessage


# =============================================================================
# CONFIG
# =============================================================================

RULE_NAME = "{rule_name}"
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "categorizer" / RULE_NAME


# =============================================================================
# POSITIVE TESTS
# =============================================================================

'''

    # Добавляем позитивные тесты
    if positive_cases:
        test_code += f"""@allure.feature("Kafka Categorizer")
@allure.story("{rule_name} — Positive")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize("case_id,json_file", [
"""
        for case_id, json_path in positive_cases:
            # Ispolzuem data_dir dlya polucheniya otnositelnogo puti
            relative_path = f"{rule_name}/{json_path.name}"
            test_code += f'    ("{case_id}", "{relative_path}"),\n'

        test_code += f'''])
def test_{rule_name.lower()}_positive(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Позитивный тест: правило {rule_name} должно сработать.

    Args:
        case_id: ID тест-кейса (P1, P2, G1...)
        json_file: Путь к JSON-файлу с сообщением
    """
    # Arrange
    data_path = Path(__file__).parent.parent.parent / "data" / "categorizer" / json_file
    message = OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))

    # Act
    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=RULE_NAME,
        timeout=30.0,
    )

    # Assert
    assert result["found"], f"Результат категоризации должен быть найден (case: {{case_id}})"
    assert result["ruleName"] == RULE_NAME, (
        f"Ожидалось правило {{RULE_NAME}}, получено: {{result['ruleName']}} (case: {{case_id}})"
    )
    assert len(result["markupItems"]) > 0, "markupItems не должен быть пустым"


'''

    # Добавляем негативные тесты
    if negative_cases:
        test_code += f"""
# =============================================================================
# NEGATIVE TESTS
# =============================================================================

@allure.feature("Kafka Categorizer")
@allure.story("{rule_name} — Negative")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize("case_id,json_file", [
"""
        for case_id, json_path in negative_cases:
            relative_path = f"{rule_name}/{json_path.name}"
            test_code += f'    ("{case_id}", "{relative_path}"),\n'

        test_code += f'''])
def test_{rule_name.lower()}_negative(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Негативный тест: правило {rule_name} НЕ должно сработать.

    Args:
        case_id: ID тест-кейса (N1, N2...)
        json_file: Путь к JSON-файлу с сообщением
    """
    # Arrange
    data_path = Path(__file__).parent.parent.parent / "data" / "categorizer" / json_file
    message = OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))

    # Act
    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=None,
        timeout=30.0,
    )

    # Assert
    assert result["found"], f"Результат категоризации должен быть найден (case: {{case_id}})"
    assert result["ruleName"] != RULE_NAME, (
        f"Правило {{RULE_NAME}} НЕ должно сработать, но сработало (case: {{case_id}})"
    )


'''

    # Добавляем граничные тесты
    if boundary_cases:
        test_code += f"""
# =============================================================================
# BOUNDARY TESTS
# =============================================================================

@allure.feature("Kafka Categorizer")
@allure.story("{rule_name} — Boundary")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize("case_id,json_file", [
"""
        for case_id, json_path in boundary_cases:
            relative_path = f"{rule_name}/{json_path.name}"
            test_code += f'    ("{case_id}", "{relative_path}"),\n'

        test_code += f'''])
def test_{rule_name.lower()}_boundary(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Граничный тест: проверка пограничных условий для {rule_name}.

    Args:
        case_id: ID тест-кейса (B1, B2...)
        json_file: Путь к JSON-файлу с сообщением
    """
    # Arrange
    data_path = Path(__file__).parent.parent.parent / "data" / "categorizer" / json_file
    message = OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))

    # Act
    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=None,  # Может сработать или нет — проверяем что результат есть
        timeout=30.0,
    )

    # Assert
    assert result["found"], f"Результат категоризации должен быть найден (case: {{case_id}})"
    # Граничные тесты могут срабатывать на другие правила — это нормально


'''

    # Добавляем специальные тесты
    if special_cases:
        test_code += f"""
# =============================================================================
# SPECIAL TESTS
# =============================================================================

@allure.feature("Kafka Categorizer")
@allure.story("{rule_name} — Special")
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize("case_id,json_file", [
"""
        for case_id, json_path in special_cases:
            relative_path = f"{rule_name}/{json_path.name}"
            test_code += f'    ("{case_id}", "{relative_path}"),\n'

        test_code += f'''])
def test_{rule_name.lower()}_special(
    kafka_client: KafkaCategorizerClient,
    case_id: str,
    json_file: str,
):
    """
    Специальный тест: особые сценарии для {rule_name}.

    Args:
        case_id: ID тест-кейса (S1, S2...)
        json_file: Путь к JSON-файлу с сообщением
    """
    # Arrange
    data_path = Path(__file__).parent.parent.parent / "data" / "categorizer" / json_file
    message = OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))

    # Act
    result = kafka_client.send_and_verify(
        message=message,
        expected_rule=None,
        timeout=30.0,
    )

    # Assert
    assert result["found"], f"Результат категоризации должен быть найден (case: {{case_id}})"


'''

    # Записываем файл
    output_file.write_text(test_code, encoding="utf-8")
    return output_file


def print_generation_summary(total_rules: int, total_tests: int, results: dict[str, int], output_dir: Path) -> None:
    """Вывести сводку по сгенерированным тестам."""
    print("=" * 60)
    print("[SUMMARY] СВОДКА")
    print("=" * 60)
    print(f"Всего правил: {total_rules}")
    print(f"Всего тестов: {total_tests}")
    print()

    sorted_rules = sorted(results.items(), key=lambda x: x[1], reverse=True)
    print("Топ-10 правил по количеству тестов:")
    for i, (rule, count) in enumerate(sorted_rules[:10], 1):
        print(f"  {i:2d}. {rule}: {count} тестов")

    if len(sorted_rules) > 10:
        print(f"  ... и ещё {len(sorted_rules) - 10} правил")

    print()
    print(f"[DONE] Тесты сохранены в: {output_dir}")
    print()
    print("[CMD] Запуск тестов:")
    print("   pytest tests/kafka/categorizer/ -v")
    print()


def main():
    """Главная функция."""
    # Пути
    project_root = Path(__file__).parent.parent
    data_dir = project_root / "data" / "categorizer"
    output_dir = project_root / "tests" / "kafka" / "categorizer"

    # Создаём директорию вывода
    output_dir.mkdir(parents=True, exist_ok=True)

    # Создаём __init__.py
    (output_dir / "__init__.py").write_text("# Kafka categorizer tests\n", encoding="utf-8")

    print(f"[DATA] Директория данных: {data_dir}")
    print(f"[OUT] Директория вывода: {output_dir}")
    print()

    # Находим все директории правил
    rule_dirs = sorted([d for d in data_dir.iterdir() if d.is_dir()])

    print(f"[INFO] Найдено {len(rule_dirs)} директорий правил")
    print()

    total_rules = 0
    total_tests = 0
    results = {}

    for rule_dir in rule_dirs:
        rule_name = rule_dir.name

        # Находим все JSON-файлы
        json_files = sorted(rule_dir.glob("*.json"))

        if not json_files:
            continue

        # Формируем список тест-кейсов
        test_cases = []
        for json_file in json_files:
            case_id = json_file.stem  # P1, N1, B1...
            test_cases.append((case_id, json_file))

        print(f"[RULE] {rule_name}: {len(test_cases)} тестов")

        # Генерируем файл тестов
        try:
            output_file = generate_test_file_for_rule(rule_name, test_cases, output_dir, data_dir)
            print(f"  [OK] Создан: {output_file.relative_to(project_root)}")
            total_rules += 1
            total_tests += len(test_cases)
            results[rule_name] = len(test_cases)
        except Exception as e:
            print(f"  ❌ Ошибка генерации: {e}")

            traceback.print_exc()

        print()

    print_generation_summary(total_rules, total_tests, results, output_dir)

    return 0


if __name__ == "__main__":
    sys.exit(main())
