"""Ensure tracked Postman environments contain no credentials."""

import json
from pathlib import Path


ROOT = Path(__file__).parents[2]
TRACKED_ENVIRONMENTS = [
    ROOT / "postman" / "AUSN_Full_Test_Environment.postman_environment.json",
    ROOT / "postman" / "environments" / "AUSN_Full_Test_Environment.postman_environment.json",
]
SECRET_KEYS = {
    "admin_auth_client_secret",
    "admin_auth_password",
    "admin_auth_token",
    "graylog_password",
}


def _environment_values(path: Path) -> dict[str, str]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return {str(item.get("key", "")): str(item.get("value", "")).strip() for item in payload.get("values", [])}


def test_tracked_postman_environments_do_not_contain_secrets() -> None:
    failures: list[str] = []

    for path in TRACKED_ENVIRONMENTS:
        values = _environment_values(path)
        failures.extend(f"{path.name}:{key}" for key in sorted(SECRET_KEYS) if values.get(key))

    assert not failures, "Tracked secrets found:\n" + "\n".join(failures)


def test_tracked_postman_environments_are_identical() -> None:
    left, right = TRACKED_ENVIRONMENTS
    assert left.read_text(encoding="utf-8") == right.read_text(encoding="utf-8")
