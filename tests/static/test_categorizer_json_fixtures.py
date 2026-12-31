"""Validate categorizer JSON fixtures tracked by the repository."""

import json
from pathlib import Path


DATA_ROOT = Path(__file__).parents[2] / "data" / "categorizer"


def test_all_categorizer_json_fixtures_are_valid_json() -> None:
    errors: list[str] = []
    paths = sorted(DATA_ROOT.rglob("*.json"))

    assert paths, f"No categorizer JSON fixtures found under {DATA_ROOT}"

    for path in paths:
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            rel = path.relative_to(DATA_ROOT)
            errors.append(f"{rel}: {exc.msg} at line {exc.lineno}, column {exc.colno}")

    assert not errors, "Invalid categorizer JSON fixtures:\n" + "\n".join(errors)
