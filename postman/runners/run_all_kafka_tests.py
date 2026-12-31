#!/usr/bin/env python3
# ruff: noqa: T201
"""Run all Kafka Categorizer Postman collections from manual-regression."""

from __future__ import annotations

import subprocess
import sys
from datetime import UTC
from datetime import datetime
from pathlib import Path


def run_all_kafka_tests() -> bool:
    base_dir = Path(__file__).resolve().parents[2]
    collections_dir = base_dir / "postman" / "collections" / "manual-regression"
    env_file = base_dir / "postman" / "environments" / "AUSN_Full_Test_Environment.postman_environment.json"
    reports_dir = base_dir / ".reports" / "postman-kafka-categorizer"
    reports_dir.mkdir(parents=True, exist_ok=True)

    collections = sorted(collections_dir.glob("kafka_categorizer_*.postman_collection.json"))
    if not collections:
        print(f"Kafka Categorizer collections were not found: {collections_dir}")
        return False
    if not env_file.exists():
        print(f"Environment file was not found: {env_file}")
        return False

    timestamp = datetime.now(UTC).strftime("%Y-%m-%d_%H-%M-%S")
    failed: list[str] = []
    print(f"Kafka Categorizer collections found: {len(collections)}")

    for collection in collections:
        report_file = reports_dir / f"{collection.stem}_{timestamp}.json"
        cmd = [
            "newman",
            "run",
            str(collection),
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
        print(f"Collection: {collection.name}")
        result = subprocess.run(cmd, text=True, encoding="utf-8", check=False)  # noqa: S603
        if result.returncode != 0:
            failed.append(collection.name)

    if failed:
        print("Failed collections:")
        for name in failed:
            print(f"- {name}")
        return False

    print("All Kafka Categorizer collections completed successfully")
    return True


if __name__ == "__main__":
    sys.exit(0 if run_all_kafka_tests() else 1)
