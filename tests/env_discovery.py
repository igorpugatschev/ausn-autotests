"""Locate the QA runtime environment file without copying secrets."""

import os
import shutil
import subprocess
from pathlib import Path


class EnvFileConfigurationError(RuntimeError):
    """Raised when an explicitly configured environment file is invalid."""


def discover_env_file(project_root: Path) -> Path | None:
    """Return the environment file for the current QA checkout."""
    local_env = project_root / ".env"
    if local_env.is_file():
        return local_env

    explicit_value = os.getenv("AUSN_QA_ENV_FILE", "").strip()
    if explicit_value:
        explicit_env = Path(explicit_value).expanduser()
        if not explicit_env.is_file():
            raise EnvFileConfigurationError(
                f"AUSN_QA_ENV_FILE points to a missing file: {explicit_env}",
            )
        return explicit_env.resolve()

    return _find_main_checkout_env(project_root)


def _find_main_checkout_env(project_root: Path) -> Path | None:
    git_executable = shutil.which("git")
    if git_executable is None:
        return None

    try:
        result = subprocess.run(  # noqa: S603 - executable and arguments are controlled
            [
                git_executable,
                "-C",
                str(project_root),
                "rev-parse",
                "--path-format=absolute",
                "--git-common-dir",
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None

    common_dir = Path(result.stdout.strip())
    candidate = common_dir.parent / ".env"
    return candidate.resolve() if candidate.is_file() else None
