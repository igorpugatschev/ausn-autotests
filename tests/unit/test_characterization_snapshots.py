"""Unit tests for characterization snapshot helpers."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import cast

import pytest

import tests.characterization.conftest as characterization_conftest
import tests.characterization.test_golden_master_post as golden_master_post
import tests.characterization.test_golden_master_put_delete as golden_master_put_delete


class _FakeParser:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, object]]] = []

    def addoption(self, name: str, **kwargs: object) -> None:
        self.calls.append((name, kwargs))


class _FakeResponse:
    def __init__(
        self,
        *,
        status_code: int = 200,
        text: str = '{"ok": true}',
        json_data: dict[str, object] | None = None,
        json_exception: Exception | None = None,
    ) -> None:
        self.status_code = status_code
        self.text = text
        default_json_data: dict[str, object] = {"ok": True}
        self._json_data = json_data if json_data is not None else default_json_data
        self._json_exception = json_exception

    def json(self) -> dict[str, object]:
        if self._json_exception is not None:
            raise self._json_exception
        return self._json_data


class _FakeClient:
    def __init__(self, response: _FakeResponse, get_response: _FakeResponse | None = None) -> None:
        self._response = response
        self._get_response = get_response or response

    def put(self, *_args: object, **_kwargs: object) -> _FakeResponse:
        return self._response

    def get(self, *_args: object, **_kwargs: object) -> _FakeResponse:
        return self._get_response

    def post(self, *_args: object, **_kwargs: object) -> _FakeResponse:
        return self._response


def _snapshot_path(tmp_path: Path, snapshot_name: str) -> Path:
    return tmp_path / f"{snapshot_name}.json"


def _read_snapshot(snapshot_file: Path) -> object:
    return json.loads(snapshot_file.read_text(encoding="utf-8"))


def _call_update_snapshots_fixture(option_value: bool) -> bool:
    fixture_body = cast(Any, characterization_conftest.update_snapshots).__wrapped__
    request = SimpleNamespace(config=SimpleNamespace(getoption=lambda name: option_value))
    return fixture_body(request)


def test_pytest_addoption_registers_update_snapshots_flag() -> None:
    parser = _FakeParser()

    characterization_conftest.pytest_addoption(parser)

    assert parser.calls == [
        (
            "--update-snapshots",
            {
                "action": "store_true",
                "default": False,
                "help": "Update characterization JSON snapshots explicitly.",
            },
        )
    ]


@pytest.mark.parametrize(("option_value", "expected"), [(False, False), (True, True)])
def test_update_snapshots_fixture_returns_cli_option(option_value: bool, expected: bool) -> None:
    assert _call_update_snapshots_fixture(option_value) is expected


def test_assert_snapshot_matches_missing_baseline_raises_without_writing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(characterization_conftest, "SNAPSHOTS_DIR", tmp_path)

    with pytest.raises(AssertionError, match=r"Snapshot does not exist: missing_baseline"):
        characterization_conftest.assert_snapshot_matches({"id": 1}, "missing_baseline")

    assert not _snapshot_path(tmp_path, "missing_baseline").exists()


def test_assert_snapshot_matches_update_mode_writes_normalized_snapshot(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(characterization_conftest, "SNAPSHOTS_DIR", tmp_path)

    result = characterization_conftest.assert_snapshot_matches(
        {
            "id": 1,
            "timestamp": "2026-07-13T12:00:00Z",
            "nested": {"email": "hidden@example.com", "value": 5},
        },
        "create_or_update",
        update=True,
    )

    assert result is True
    assert _read_snapshot(_snapshot_path(tmp_path, "create_or_update")) == {
        "id": 1,
        "nested": {"value": 5},
    }


def test_assert_snapshot_matches_mismatch_raises_without_overwriting_snapshot(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snapshot_file = _snapshot_path(tmp_path, "mismatch_case")
    snapshot_file.write_text(json.dumps({"value": "expected"}, indent=2), encoding="utf-8")
    monkeypatch.setattr(characterization_conftest, "SNAPSHOTS_DIR", tmp_path)

    with pytest.raises(AssertionError, match=r"Snapshot mismatch for mismatch_case"):
        characterization_conftest.assert_snapshot_matches({"value": "actual"}, "mismatch_case")

    assert _read_snapshot(snapshot_file) == {"value": "expected"}


def test_assert_snapshot_matches_update_mode_overwrites_existing_snapshot(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snapshot_file = _snapshot_path(tmp_path, "overwrite_case")
    snapshot_file.write_text(json.dumps({"value": "old"}, indent=2), encoding="utf-8")
    monkeypatch.setattr(characterization_conftest, "SNAPSHOTS_DIR", tmp_path)

    result = characterization_conftest.assert_snapshot_matches(
        {"value": "new", "requestId": "volatile"},
        "overwrite_case",
        update=True,
    )

    assert result is True
    assert _read_snapshot(snapshot_file) == {"value": "new"}


def test_put_characterization_ignores_invalid_json_but_not_snapshot_assertion(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    test_case = golden_master_put_delete.TestGoldenMasterTaxpayerPUT()

    monkeypatch.setattr(
        golden_master_put_delete,
        "assert_snapshot_matches",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("mismatch")),
    )

    with pytest.raises(AssertionError, match="mismatch"):
        test_case.test_update_taxpayer_contacts(_FakeClient(_FakeResponse()), False)

    monkeypatch.setattr(
        golden_master_put_delete,
        "assert_snapshot_matches",
        lambda *_args, **_kwargs: pytest.fail("snapshot assertion should not run"),
    )

    test_case.test_update_taxpayer_contacts(
        _FakeClient(
            _FakeResponse(json_exception=ValueError("invalid json")),
            get_response=_FakeResponse(json_data={"phone": "70000000000", "email": "old@example.com"}),
        ),
        False,
    )


def test_post_characterization_ignores_invalid_json_but_not_snapshot_assertion(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    test_case = golden_master_post.TestGoldenMasterFeatureFlags()

    monkeypatch.setattr(
        golden_master_post,
        "assert_snapshot_matches",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("mismatch")),
    )

    with pytest.raises(AssertionError, match="mismatch"):
        test_case.test_set_feature_flag(_FakeClient(_FakeResponse()), False)

    monkeypatch.setattr(
        golden_master_post,
        "assert_snapshot_matches",
        lambda *_args, **_kwargs: pytest.fail("snapshot assertion should not run"),
    )

    test_case.test_set_feature_flag(_FakeClient(_FakeResponse(json_exception=ValueError("invalid json"))), False)
