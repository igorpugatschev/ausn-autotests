#!/usr/bin/env python3
# ruff: noqa: T201
"""Run one Postman collection by name."""

from __future__ import annotations

import subprocess
import sys
from datetime import UTC
from datetime import datetime
from pathlib import Path


SEARCH_DIRS = (
    "postman/collections/manual-regression",
    "postman/collections/rest-api",
    "postman/collections/tooling-controller",
)


def find_collection(base_dir: Path, collection_name: str) -> Path | None:
    for rel_dir in SEARCH_DIRS:
        collections_dir = base_dir / rel_dir
        for path in sorted(collections_dir.glob("*.postman_collection.json")):
            if path.stem == collection_name or collection_name in path.name:
                return path
    return None


def run_single_collection(collection_name: str) -> bool:
    base_dir = Path(__file__).resolve().parents[2]
    env_file = base_dir / "postman" / "environments" / "AUSN_Full_Test_Environment.postman_environment.json"
    reports_dir = base_dir / ".reports" / "postman-single"
    collection_file = find_collection(base_dir, collection_name)

    if not collection_file:
        print(f"Collection was not found: {collection_name}")
        print("Available collections:")
        for rel_dir in SEARCH_DIRS:
            print(f"- {base_dir / rel_dir}")
        return False
    if not env_file.exists():
        print(f"Environment file was not found: {env_file}")
        return False

    reports_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(UTC).strftime("%Y-%m-%d_%H-%M-%S")
    report_file = reports_dir / f"{collection_file.stem}_{timestamp}.json"

    cmd = [
        "newman",
        "run",
        str(collection_file),
        "--environment",
        str(env_file),
        "--reporters",
        "cli,json",
        "--reporter-json-export",
        str(report_file),
        "--timeout-request",
        "10000",
        "--timeout-script",
        "10000",
        "--timeout",
        "60000",
    ]
    print(f"Collection: {collection_file}")
    print(f"Environment: {env_file}")
    print(f"Report: {report_file}")
    result = subprocess.run(cmd, text=True, encoding="utf-8", check=False)  # noqa: S603
    return result.returncode == 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python postman/runners/run_single_collection.py <collection_name>")
        print("Examples:")
        print("  python postman/runners/run_single_collection.py kafka_categorizer_acquiring")
        print("  python postman/runners/run_single_collection.py api_uc01_dashboard")
        print("  python postman/runners/run_single_collection.py UC-01_Dashboard")
        sys.exit(1)
    sys.exit(0 if run_single_collection(sys.argv[1]) else 1)
