# Worktree Environment Discovery Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Сделать загрузку канонического `.env` автоматической для любого Git worktree QA-репозитория без копирования секретов.

**Architecture:** Выделить обнаружение `.env` в чистый bootstrap-модуль `tests.env_discovery`, который не импортирует `src`, сначала проверяет текущий checkout, затем явный `AUSN_QA_ENV_FILE`, затем основной checkout через `git rev-parse --git-common-dir`. `tests/conftest.py` вызывает модуль до импорта `settings`, поэтому существующие fixtures получают те же переменные независимо от места запуска.

**Tech Stack:** Python 3.12, pathlib, subprocess, python-dotenv, pytest, Ruff, mypy, Git worktree.

## Global Constraints

- `.env` не копируется, не создаётся и не добавляется в Git.
- Значения credentials не изменяются и не выводятся.
- Контракт admin API и `get_admin_bearer_token` не меняются.
- Локальный `.env` текущего checkout имеет наивысший приоритет.
- Явный `AUSN_QA_ENV_FILE` применяется при отсутствии локального `.env`.
- Несуществующий явно заданный файл вызывает понятную ошибку конфигурации.
- Git fallback не должен ломать запуск вне Git.

---

### Task 1: Чистый модуль обнаружения `.env`

**Files:**
- Create: `tests/env_discovery.py`
- Create: `tests/unit/test_env_discovery.py`

**Interfaces:**
- Consumes: `project_root: pathlib.Path`, `os.environ`, команда `git rev-parse --git-common-dir`.
- Produces: `EnvFileConfigurationError`, `discover_env_file(project_root: Path) -> Path | None`.

- [ ] **Step 1: Написать тесты приоритетов и ошибок**

```python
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

    assert discover_env_file(tmp_path) == explicit_env


def test_rejects_missing_explicit_env(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    missing = tmp_path / "missing.env"
    monkeypatch.setenv("AUSN_QA_ENV_FILE", str(missing))

    with pytest.raises(EnvFileConfigurationError, match="AUSN_QA_ENV_FILE"):
        discover_env_file(tmp_path)
```

- [ ] **Step 2: Запустить тесты и подтвердить RED**

Run: `.venv\Scripts\python.exe -m pytest tests\unit\test_env_discovery.py -q`

Expected: FAIL при импорте отсутствующего `tests.env_discovery`.

- [ ] **Step 3: Реализовать локальный и явный поиск**

```python
class EnvFileConfigurationError(RuntimeError):
    """Invalid explicit QA environment file configuration."""


def discover_env_file(project_root: Path) -> Path | None:
    local_env = project_root / ".env"
    if local_env.is_file():
        return local_env

    explicit_value = os.getenv("AUSN_QA_ENV_FILE", "").strip()
    if explicit_value:
        explicit_env = Path(explicit_value).expanduser()
        if not explicit_env.is_file():
            raise EnvFileConfigurationError(
                f"AUSN_QA_ENV_FILE points to a missing file: {explicit_env}"
            )
        return explicit_env.resolve()

    return None
```

- [ ] **Step 4: Запустить тесты и подтвердить GREEN**

Run: `.venv\Scripts\python.exe -m pytest tests\unit\test_env_discovery.py -q`

Expected: `3 passed`.

- [ ] **Step 5: Написать failing-тест реального Git worktree**

Тест создаёт временный Git-репозиторий, коммит, отдельный worktree без `.env`
и проверяет, что `discover_env_file(worktree)` возвращает `.env` основного
checkout. Дополнительно тест вне Git проверяет `None`.

```python
def test_finds_main_checkout_env_from_git_worktree(tmp_path: Path) -> None:
    repository = tmp_path / "repository"
    worktree = tmp_path / "worktree"
    repository.mkdir()
    _git(repository, "init")
    (repository / "tracked.txt").write_text("tracked\n", encoding="utf-8")
    _git(repository, "add", "tracked.txt")
    _git(repository, "-c", "user.name=QA", "-c", "user.email=qa@example.test", "commit", "-m", "init")
    _git(repository, "worktree", "add", "-b", "test-worktree", str(worktree))
    main_env = repository / ".env"
    main_env.write_text("ADMIN_AUTH_USERNAME=synthetic\n", encoding="utf-8")

    assert discover_env_file(worktree) == main_env.resolve()


def test_returns_none_outside_git_without_env(tmp_path: Path) -> None:
    assert discover_env_file(tmp_path) is None
```

- [ ] **Step 6: Запустить тесты и подтвердить RED**

Run: `.venv\Scripts\python.exe -m pytest tests\unit\test_env_discovery.py -q`

Expected: worktree-тест FAIL, потому что Git fallback ещё не реализован.

- [ ] **Step 7: Реализовать Git fallback**

```python
def _find_main_checkout_env(project_root: Path) -> Path | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(project_root), "rev-parse", "--path-format=absolute", "--git-common-dir"],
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
```

После проверки явного файла `discover_env_file` возвращает
`_find_main_checkout_env(project_root)`.

- [ ] **Step 8: Запустить тесты и подтвердить GREEN**

Run: `.venv\Scripts\python.exe -m pytest tests\unit\test_env_discovery.py -q`

Expected: `5 passed`.

- [ ] **Step 9: Commit**

```powershell
git add tests/env_discovery.py tests/unit/test_env_discovery.py
git commit -m "fix: обнаруживать env основного checkout в worktree"
```

### Task 2: Подключение к глобальным fixtures

**Files:**
- Modify: `tests/conftest.py:11-25`
- Modify: `tests/unit/test_env_discovery.py`

**Interfaces:**
- Consumes: `discover_env_file(project_root: Path) -> Path | None`.
- Produces: загрузка найденного файла через `load_dotenv(..., override=True)` до импорта `src.config.settings`.

- [ ] **Step 1: Добавить subprocess-тест загрузки settings из worktree**

Тест создаёт временный Git worktree, записывает в основной `.env` только
синтетические значения admin-настроек и запускает Python из worktree. Скрипт
импортирует `tests.conftest` и выводит только булевы признаки заполненности:

```python
script = (
    "import tests.conftest as fixtures; "
    "s = fixtures.settings; "
    "print(bool(s.admin_auth_url), bool(s.admin_auth_username), "
    "bool(s.admin_auth_password), bool(s.admin_auth_provider))"
)
result = subprocess.run(
    [sys.executable, "-c", script],
    cwd=worktree,
    check=True,
    capture_output=True,
    text=True,
)
assert "True True True True" in result.stdout
assert "synthetic-fixture-value" not in result.stdout
```

- [ ] **Step 2: Запустить subprocess-тест и подтвердить RED**

Run: `.venv\Scripts\python.exe -m pytest tests\unit\test_env_discovery.py -q`

Expected: subprocess-тест FAIL, потому что `tests/conftest.py` проверяет только
локальный `.env`.

- [ ] **Step 3: Подключить discovery до импорта settings**

```python
from tests.env_discovery import discover_env_file


project_root = Path(__file__).parent.parent
env_file = discover_env_file(project_root)
if env_file is not None:
    load_dotenv(str(env_file), override=True)
    print(f"Loaded .env from {env_file}")
```

- [ ] **Step 4: Запустить unit-набор и подтвердить GREEN**

Run: `.venv\Scripts\python.exe -m pytest tests\unit\test_env_discovery.py tests\unit\test_admin_auth_fixtures.py -q`

Expected: все тесты PASS, вывод не содержит синтетического пароля.

- [ ] **Step 5: Commit**

```powershell
git add tests/conftest.py tests/unit/test_env_discovery.py
git commit -m "test: загружать канонический env в QA worktree"
```

### Task 3: Quality gate и live post-fix retest

**Files:**
- Verify: `tests/env_discovery.py`
- Verify: `tests/conftest.py`
- Verify: `tests/unit/test_env_discovery.py`
- Verify: `tests/unit/test_admin_auth_fixtures.py`

**Interfaces:**
- Consumes: готовое обнаружение `.env`.
- Produces: доказательство отсутствия регрессии и доступности динамической admin-аутентификации из worktree.

- [ ] **Step 1: Проверить форматирование, lint и типы**

```powershell
.venv\Scripts\python.exe -m ruff check tests/env_discovery.py tests/conftest.py tests/unit/test_env_discovery.py
.venv\Scripts\python.exe -m ruff format --check tests/env_discovery.py tests/conftest.py tests/unit/test_env_discovery.py
.venv\Scripts\python.exe -m mypy tests/env_discovery.py tests/conftest.py tests/unit/test_env_discovery.py
```

Expected: все команды завершаются с exit code `0`.

- [ ] **Step 2: Проверить runtime-конфигурацию без раскрытия значений**

```powershell
.venv\Scripts\python.exe -c "import tests.conftest as f; s=f.settings; print({'admin_url': bool(s.admin_auth_url), 'admin_username': bool(s.admin_auth_username), 'admin_password': bool(s.admin_auth_password), 'admin_provider': bool(s.admin_auth_provider)})"
```

Expected: все четыре признака `True`; значения credentials не выводятся.

- [ ] **Step 3: Выполнить post-fix retest авторизованного сценария**

Run: `.venv\Scripts\python.exe -m pytest tests\api\test_admin_registration_restart.py -q -k "not unauthorized"`

Expected: сценарии больше не падают с `Dynamic admin auth is required`.
Любое последующее продуктовое, DB или тест-данное падение классифицируется
отдельно и не считается возвратом worktree-дефекта.

- [ ] **Step 4: Проверить diff и отсутствие секретов**

```powershell
git diff develop...HEAD --check
git diff develop...HEAD --stat
rg -n "ADMIN_AUTH_PASSWORD=.*|synthetic-fixture-value" src tests docs/superpowers/plans/2026-07-24-worktree-env-discovery.md
```

Expected: diff чист; реальные значения отсутствуют; синтетическое значение
встречается только как тестовая строка и не выводится тестом.

- [ ] **Step 5: Зафиксировать изменения плана**

```powershell
git add docs/superpowers/plans/2026-07-24-worktree-env-discovery.md
git commit -m "docs: спланировать загрузку env в QA worktree"
```

### Task 4: Git-flow и актуализация индекса

**Files:**
- Merge only; новых файлов не создаётся.

**Interfaces:**
- Consumes: проверенную ветку `codex/worktree-env-discovery`.
- Produces: изменения в `develop` и `main`, обновлённое зеркало и индекс SocratiCode.

- [ ] **Step 1: Merge рабочей ветки в актуальный `develop`**

В основном checkout выполнить `git switch develop`, `git pull --ff-only`,
`git merge --no-ff codex/worktree-env-discovery`, затем повторить узкие unit,
Ruff и mypy проверки.

- [ ] **Step 2: Удалить чистый временный worktree**

Проверить `git status --short` внутри worktree. При чистом состоянии выполнить
`git worktree remove C:\Users\qa\PycharmProjects\ausn-qa-project-worktrees\worktree-env-discovery`.

- [ ] **Step 3: Push `develop`, merge в `main`, push `main`**

Выполнить `git push origin develop`, затем обновить `main`, выполнить
`git merge --no-ff develop`, повторить узкую проверку и `git push origin main`.
Force-push запрещён.

- [ ] **Step 4: Обновить зеркало и SocratiCode**

В `C:\work\ausn\ausn-autotests` выполнить `git pull --ff-only`, затем
`codebase_update`, дождаться зелёного `codebase_status` и обязательно выполнить
`codebase_watch(action="stop")`.
