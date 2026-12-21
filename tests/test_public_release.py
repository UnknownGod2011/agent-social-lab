"""Public release gates reject live state and accidental credentials."""
import json

import pytest

from scripts.build_public_release import public_environment, verify_static


def fixture(tmp_path):
    (tmp_path / "demo/api").mkdir(parents=True)
    (tmp_path / "index.html").write_text("<html>Recorded mock demonstration</html>")
    (tmp_path / "demo/api/runs.json").write_text(json.dumps([{"id":"mock-fixture","config":{"provider":"mock"}}]))
    (tmp_path / "demo/api/studies.json").write_text("[]")
    (tmp_path / "demo/api/health.json").write_text(json.dumps({"providers":{
        "gemini":{"configured_keys":0},"deepseek":{"configured":False},"openai":{"configured":False}}}))
    return tmp_path


def test_public_environment_drops_named_keys_and_manifest(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY_1", "not-a-real-credential")
    monkeypatch.setenv("GEMINI_CREDENTIALS_JSON", "private-manifest")
    monkeypatch.setenv("GEMINI_HEALTH_EPOCH", "invalid-private-setting")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "not-a-real-credential")
    env = public_environment()
    assert "GEMINI_API_KEY_1" not in env
    assert env["GEMINI_CREDENTIALS_JSON"] == env["DEEPSEEK_API_KEY"] == ""
    assert env["GEMINI_HEALTH_EPOCH"] == "1"
    assert env["PYTHON_DOTENV_DISABLED"] == "1"


def test_public_release_rejects_live_recording_and_configured_credentials(tmp_path):
    root = fixture(tmp_path)
    assert verify_static(root) == 4
    (root / "demo/api/runs.json").write_text(json.dumps([{"config":{"provider":"deepseek"}}]))
    with pytest.raises(ValueError, match="explicitly mock"):
        verify_static(root)
    (root / "demo/api/runs.json").write_text(json.dumps([{"id":"mock-fixture","config":{"provider":"mock"}}]))
    (root / "demo/api/health.json").write_text('{"providers":{"gemini":{"configured_keys":8}}}')
    with pytest.raises(ValueError, match="configured provider"):
        verify_static(root)


@pytest.mark.parametrize("collection", ["runs", "studies"])
def test_unindexed_recording_is_rejected_even_when_index_is_mock(tmp_path, collection):
    root = fixture(tmp_path)
    folder = root / "demo/api" / collection
    folder.mkdir()
    (folder / "private-live.json").write_text('{"config":{"provider":"deepseek"}}')
    with pytest.raises(ValueError, match="Unindexed recording"):
        verify_static(root)


def test_linked_directory_cannot_hide_unscanned_private_files(tmp_path):
    root = fixture(tmp_path / "public")
    private = tmp_path / "private"
    private.mkdir()
    (private / "private.py").write_text("private API source")
    (root / "linked").symlink_to(private, target_is_directory=True)
    with pytest.raises(ValueError, match="Symbolic links"):
        verify_static(root)


@pytest.mark.parametrize("name,content", [
    ("leak.js", "AQ." + "testOnlyCanaryNeverReal" * 2),
    (".env", "PRIVATE=example"),
    ("lab.sqlite3", "database"),
    ("main.py", "private API source"),
])
def test_private_artifacts_never_pass_release_gate(tmp_path, name, content):
    root = fixture(tmp_path)
    (root / name).write_text(content)
    with pytest.raises(ValueError):
        verify_static(root)


def test_vercel_cannot_discover_local_research_controls():
    from engine.study import implementation
    from scripts.build_public_release import ROOT

    # Vercel scans the source checkout after the static output check.
    assert not any(p.is_file() and "__pycache__" not in p.parts for p in (ROOT / "api").rglob("*"))
    assert {"lab_api/main.py", "lab_api/studies.py"} <= implementation()["files"].keys()
