#!/usr/bin/env python3
"""
Скрипт для извлечения JSON-данных из markdown файлов документации правил категоризатора.

Извлекает все JSON-примеры (```json ... ```) из файлов docs/categorizer-wiki/categorize-rules/*.md
и сохраняет в data/categorizer/{RULE_NAME}/{case_id}.json

Особенности:
- Ищет блоки ```json которые содержат "type": "OPERATION"
- Определяет тип кейса по префиксу: P=positive, N=negative, B=boundary, G/S=special
- Добавляет operationIdempotencyKey если отсутствует

Запуск:
    python scripts/extract_test_data.py [--rule RULE_NAME] [--dry-run]
"""

import argparse
import json
import re
import sys
from pathlib import Path


DOCS_DIR = Path("docs/categorizer-wiki/categorize-rules")
DATA_DIR = Path("data/categorizer")


def extract_json_blocks(markdown_content: str) -> list[tuple[str, str, str]]:
    """
    Извлекает JSON-блоки из markdown.

    Returns:
        List of (case_id, json_str, expected_result_str)
    """
    results = []
    json_blocks = re.findall(
        r"```json\s*\n(.*?)```",
        markdown_content,
        re.DOTALL,
    )

    for block in json_blocks:
        if '"type": "OPERATION"' not in block:
            continue

        case_id_match = re.search(r'["\']?operationDocId["\']?\s*:\s*["\']?([A-Z]\d+)', block)
        if case_id_match:
            case_id = case_id_match.group(1)
        else:
            id_match = re.search(r'["\']?id["\']?\s*:\s*["\']?([A-Z]\d+)', block)
            case_id = id_match.group(1) if id_match else "UNKNOWN"

        results.append((case_id, block, ""))

    return results


def determine_case_type(case_id: str) -> str:
    """Определяет тип тест-кейса по ID."""
    prefix = case_id[0].upper()
    if prefix == "P":
        return "P"
    if prefix == "N":
        return "N"
    if prefix == "B":
        return "B"
    if prefix in ("G", "S"):
        return "S"
    return "P"


def clean_json(json_str: str) -> str:
    """Очищает и форматирует JSON."""
    try:
        data = json.loads(json_str)

        if "body" in data and isinstance(data["body"], dict):
            body = data["body"]

            if "operationIdempotencyKey" not in body:
                op_id = body.get("id") or body.get("operationId") or "unknown"
                body["operationIdempotencyKey"] = op_id

        return json.dumps(data, ensure_ascii=False, indent=2)
    except json.JSONDecodeError:
        return json_str


def process_markdown_file(md_path: Path, dry_run: bool = False) -> int | None:
    """
    Обрабатывает один markdown файл.

    Returns:
        Количество извлечённых кейсов или None при ошибке
    """
    rule_name = md_path.stem
    output_dir = DATA_DIR / rule_name

    if dry_run:
        print(f"  [dry-run] {rule_name}")
        content = md_path.read_text(encoding="utf-8")
        blocks = extract_json_blocks(content)
        print(f"         -> {len(blocks)} JSON-blocks")
        return len(blocks) if blocks else None

    content = md_path.read_text(encoding="utf-8")
    blocks = extract_json_blocks(content)

    if not blocks:
        print(f"  [skip] {rule_name} — нет JSON-данных")
        return None

    output_dir.mkdir(parents=True, exist_ok=True)

    count = 0
    for case_id, json_str, _ in blocks:
        case_type = determine_case_type(case_id)
        filename = f"{case_type}{case_id[1:] or count + 1}"
        output_path = output_dir / f"{filename}.json"

        cleaned = clean_json(json_str)
        output_path.write_text(cleaned + "\n", encoding="utf-8")
        count += 1

    print(f"  [ok] {rule_name} -> {count} files")
    return count


def main():
    parser = argparse.ArgumentParser(description="Извлечение JSON из markdown")
    parser.add_argument("--rule", help="Обработать только указанное правило")
    parser.add_argument("--dry-run", action="store_true", help="Показать что будет извлечено")
    args = parser.parse_args()

    if not DOCS_DIR.exists():
        print(f"Ошибка: директория {DOCS_DIR} не найдена", file=sys.stderr)
        sys.exit(1)

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    md_files = [DOCS_DIR / f"{args.rule}.md"] if args.rule else sorted(DOCS_DIR.glob("*.md"))

    total = 0
    for md_file in md_files:
        if md_file.name == "COVERAGE_SUMMARY.md":
            continue
        result = process_markdown_file(md_file, dry_run=args.dry_run)
        if result:
            total += result

    print(f"\nИтого: {total} кейсов обработано")
    return 0


if __name__ == "__main__":
    sys.exit(main())
