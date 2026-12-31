"""Run manual Postman regression collections and persist execution reports."""

from __future__ import annotations

import argparse
import importlib
import json
import shutil
import subprocess
import sys
from datetime import UTC
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import httpx
from sqlalchemy import text


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

AusnCoreSession = importlib.import_module("src.clients.database").AusnCoreSession


DEFAULT_COLLECTIONS = ROOT / "postman" / "collections" / "manual-regression"
DEFAULT_ENV = ROOT / "postman" / "AUSN_Full_Test_Environment.postman_environment.json"
REPORTS = ROOT / ".reports"


def env_value(env: dict[str, Any], key: str) -> str:
    for item in env.get("values", []):
        if item.get("key") == key:
            return str(item.get("value", ""))
    return ""


def set_env_value(env: dict[str, Any], key: str, value: str) -> None:
    for item in env.setdefault("values", []):
        if item.get("key") == key:
            item["value"] = value
            item["enabled"] = True
            return
    env["values"].append({"key": key, "value": value, "type": "default", "enabled": True})


def hydrate_admin_token(env: dict[str, Any]) -> None:
    cached_token = env_value(env, "admin_auth_token")
    if cached_token:
        set_env_value(
            env,
            "admin_auth_token",
            cached_token if cached_token.lower().startswith("bearer ") else f"Bearer {cached_token}",
        )
        return

    auth_url = env_value(env, "admin_auth_url")
    auth_provider = env_value(env, "admin_auth_provider")
    if auth_provider or auth_url.rstrip("/").endswith("/auth/login"):
        payload = {
            "login": env_value(env, "admin_auth_username"),
            "password": env_value(env, "admin_auth_password"),
        }
        if auth_provider:
            payload["provider"] = auth_provider
        response = httpx.post(
            auth_url,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=10,
        )
    else:
        response = httpx.post(
            auth_url,
            data={
                "grant_type": "password",
                "client_id": env_value(env, "admin_auth_client_id"),
                "client_secret": env_value(env, "admin_auth_client_secret"),
                "username": env_value(env, "admin_auth_username"),
                "password": env_value(env, "admin_auth_password"),
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=10,
        )
    response.raise_for_status()
    body = response.json()
    token = body.get("accessToken") or body.get("access_token")
    if not token:
        raise RuntimeError("Admin auth response does not contain accessToken")
    set_env_value(env, "admin_auth_token", f"Bearer {token}")


def manual_unbind_candidate(registration_status: str) -> str | None:
    query = text("""
        SELECT p.inn
        FROM profiles p
        WHERE p.registration_status = :registration_status
          AND p.bind_partner_status = 'BIND'
          AND NOT EXISTS (SELECT 1 FROM taxpayers_on_dbo tod WHERE tod.inn = p.inn)
          AND NOT EXISTS (SELECT 1 FROM unbind_partner_process upp WHERE upp.inn = p.inn AND upp.status IN ('INIT', 'PROCESSING'))
          AND NOT EXISTS (
              SELECT 1
              FROM message_requests mr
              WHERE mr.status = 'IN_PROGRESS'
                AND mr.type = 'BIND_PARTNER_WITH_INN_POST'
                AND mr.params = to_jsonb(CAST(p.inn AS text))
          )
          AND NOT EXISTS (SELECT 1 FROM auto_unbind_processes aup WHERE aup.inn = p.inn AND aup.status IN ('NEW', 'PROCESSING', 'FAILED'))
          AND NOT EXISTS (
              SELECT 1
              FROM eom_events ee
              WHERE ee.inn = p.inn
                AND ee.event_type = 'EventUnbound'
                AND ee.status IN ('NEW', 'PROCESSING', 'FAILED')
                AND ee.archived = false
          )
          AND NOT EXISTS (
              SELECT 1
              FROM unbind_auto_events uae
              WHERE uae.inn = p.inn
                AND uae.reason_code = 'TAXPAYER_NOT_BOUND'
                AND uae.status IN ('NEW', 'PROCESSING', 'FAILED')
          )
        ORDER BY p.updated_date DESC NULLS LAST
        LIMIT 1
    """)
    db = AusnCoreSession()
    try:
        with db.session() as session:
            row = session.execute(query, {"registration_status": registration_status}).fetchone()
            return str(row[0]) if row else None
    finally:
        db.close()


def hydrate_runtime_test_data(env: dict[str, Any]) -> None:
    candidates = {
        "manual_unbind_ausn_client_inn": manual_unbind_candidate("AUSN_CLIENT"),
        "manual_unbind_not_ausn_client_inn": manual_unbind_candidate("IS_NOT_AUSN_CLIENT"),
    }
    for key, value in candidates.items():
        if value:
            set_env_value(env, key, value)


def run_collection(collection: Path, env_path: Path, report_dir: Path) -> int:
    report = report_dir / f"{collection.stem}.newman.json"
    newman_executable = shutil.which("newman.cmd") or shutil.which("newman")
    if newman_executable is None:
        print("Newman executable not found in PATH", file=sys.stderr)
        return 127
    cmd = [
        newman_executable,
        "run",
        str(collection),
        "-e",
        str(env_path),
        "--reporters",
        "cli,json",
        "--reporter-json-export",
        str(report),
        "--timeout-request",
        "30000",
        "--timeout-script",
        "30000",
        "--delay-request",
        "50",
    ]
    # Controlled Newman invocation: executable resolved via PATH, arguments are built from CLI paths/options.
    return subprocess.run(cmd, cwd=ROOT, check=False).returncode  # noqa: S603


def main() -> int:
    parser = argparse.ArgumentParser(description="Run executable manual Postman collections through Newman.")
    parser.add_argument("--collections-dir", type=Path, default=DEFAULT_COLLECTIONS)
    parser.add_argument("--environment", type=Path, default=DEFAULT_ENV)
    parser.add_argument("--pattern", default="*.postman_collection.json")
    args = parser.parse_args()

    timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    report_dir = REPORTS / f"postman-manual-regression-{timestamp}"
    report_dir.mkdir(parents=True, exist_ok=True)

    env = json.loads(args.environment.read_text(encoding="utf-8-sig"))
    hydrate_admin_token(env)
    hydrate_runtime_test_data(env)

    total = passed = failed = 0
    with TemporaryDirectory(prefix="ausn-postman-") as temp_dir:
        runtime_env = Path(temp_dir) / "runtime-environment.postman_environment.json"
        runtime_env.write_text(json.dumps(env, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        for collection in sorted(args.collections_dir.glob(args.pattern)):
            total += 1
            code = run_collection(collection, runtime_env, report_dir)
            if code == 0:
                passed += 1
            else:
                failed += 1
            print(f"{total}\t{code}\t{collection.name}", flush=True)

    summary = {"report_dir": str(report_dir), "total": total, "passed": passed, "failed": failed}
    (report_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
