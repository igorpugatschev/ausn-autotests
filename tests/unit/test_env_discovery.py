"""Tests for QA environment-file discovery."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.env_discovery import EnvFileConfigurationError
from tests.env_discovery import discover_env_file


def _git(repository: Path, *args: str) -> None:
    git_executable = shutil.which("git")
    assert git_executable is not None
    subprocess.run(  # noqa: S603 - test controls the executable and arguments
        [git_executable, "-C", str(repository), *args],
        check=True,
        capture_output=True,
        text=True,
    )


def test_prefers_local_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    local_env = tmp_path / ".env"
    local_env.write_text("LOCAL=1\n", encoding="utf-8")
    explicit_env = tmp_path / "explicit.env"
    explicit_env.write_text("EXPLICIT=1\n", encoding="utf-8")
    monkeypatch.setenv("AUSN_QA_ENV_FILE", str(explicit_env))

    assert discover_env_file(tmp_path) == local_env


def test_uses_explicit_env_when_local_is_missing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    explicit_env = tmp_path / "explicit.env"
    explicit_env.write_text("EXPLICIT=1\n", encoding="utf-8")
    monkeypatch.setenv("AUSN_QA_ENV_FILE", str(explicit_env))

    assert discover_env_file(tmp_path) == explicit_env.resolve()


def test_rejects_missing_explicit_env(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    missing = tmp_path / "missing.env"
    monkeypatch.setenv("AUSN_QA_ENV_FILE", str(missing))

    with pytest.raises(EnvFileConfigurationError, match="AUSN_QA_ENV_FILE"):
        discover_env_file(tmp_path)


def test_finds_main_checkout_env_from_git_worktree(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = tmp_path / "repository"
    worktree = tmp_path / "worktree"
    repository.mkdir()
    _git(repository, "init")
    (repository / "tracked.txt").write_text("tracked\n", encoding="utf-8")
    _git(repository, "add", "tracked.txt")
    _git(
        repository,
        "-c",
        "user.name=QA",
        "-c",
        "user.email=qa@example.test",
        "commit",
        "-m",
        "init",
    )
    _git(repository, "worktree", "add", "-b", "test-worktree", str(worktree))
    main_env = repository / ".env"
    main_env.write_text("ADMIN_AUTH_USERNAME=synthetic\n", encoding="utf-8")
    monkeypatch.delenv("AUSN_QA_ENV_FILE", raising=False)

    assert discover_env_file(worktree) == main_env.resolve()


def test_returns_none_outside_git_without_env(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("AUSN_QA_ENV_FILE", raising=False)

    assert discover_env_file(tmp_path) is None


def test_global_fixtures_load_main_checkout_env_from_worktree(tmp_path: Path) -> None:
    source_root = Path(__file__).parents[2]
    repository = tmp_path / "repository"
    worktree = tmp_path / "worktree"
    repository.mkdir()
    shutil.copytree(source_root / "src", repository / "src")
    (repository / "tests").mkdir()
    shutil.copy2(source_root / "tests" / "__init__.py", repository / "tests" / "__init__.py")
    shutil.copy2(source_root / "tests" / "conftest.py", repository / "tests" / "conftest.py")
    shutil.copy2(source_root / "tests" / "env_discovery.py", repository / "tests" / "env_discovery.py")
    _git(repository, "init")
    _git(repository, "add", "src", "tests")
    _git(
        repository,
        "-c",
        "user.name=QA",
        "-c",
        "user.email=qa@example.test",
        "commit",
        "-m",
        "init",
    )
    _git(repository, "worktree", "add", "-b", "test-runtime-worktree", str(worktree))
    synthetic_credential = "synthetic-fixture-value"
    (repository / ".env").write_text(
        "\n".join(
            [
                "ADMIN_AUTH_URL=http://admin.test/api/v1/admin/auth/login",
                "ADMIN_AUTH_USERNAME=synthetic-user",
                f"ADMIN_AUTH_PASSWORD={synthetic_credential}",
                "ADMIN_AUTH_PROVIDER=KEYCLOAK",
            ],
        ),
        encoding="utf-8",
    )
    environment = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("ADMIN_AUTH_") and key != "AUSN_QA_ENV_FILE"
    }
    script = (
        "import tests.conftest as fixtures; "
        "settings = fixtures.settings; "
        "print(bool(settings.admin_auth_url), "
        "bool(settings.admin_auth_username), "
        "bool(settings.admin_auth_password), "
        "bool(settings.admin_auth_provider))"
    )

    result = subprocess.run(  # noqa: S603 - test controls the interpreter and script
        [sys.executable, "-c", script],
        cwd=worktree,
        check=True,
        capture_output=True,
        text=True,
        env=environment,
        timeout=30,
    )

    assert "True True True True" in result.stdout
    assert synthetic_credential not in result.stdout
