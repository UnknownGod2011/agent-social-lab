"""Report fixtures stay in temporary folders and never execute submitted code."""

import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest

from engine.meeting import cells
from scripts.meeting_report import generate


def session(root, kind="exploratory-live"):
    slots = cells(1512)
    plan = dict(kind=kind, model="deepseek-flash", cells=slots, start_utc="2026-12-21T12:00:00Z",
                limit_micro_cny=10_000_000)
    (root / "plan.json").write_text(json.dumps(plan))
    team = root / next(c["slot"] for c in slots if c["department"] == "B")
    team.mkdir()
    return team


def record(team, *events):
    with (team / "events.jsonl").open("a") as stream:
        for i, event in enumerate(events):
            stream.write(json.dumps({"utc": f"2026-12-21T12:00:{i:02}Z", **event}) + "\n")


def turn(content, phase="prepare", valid=True):
    return dict(kind="turn", role="qa", phase=phase, round=1, raw=json.dumps(content),
                cap=120, prompt_sha256="abc123", valid=valid)


def test_cli_empty_workspace_and_offline_preflight(tmp_path):
    session(tmp_path, "offline-preflight")
    script = Path(__file__).resolve().parents[1] / "scripts/meeting_report.py"
    subprocess.run([sys.executable, "-B", script, tmp_path], check=True)
    report = (tmp_path / "report.html").read_text(encoding="utf-8")
    assert "Offline preflight" in report and "¥0." not in report
    assert report.count("No journal records available") == 4
    assert report.count("Waitlist · unavailable") == 4
    assert "¥10.000000" in report and "0/0" not in report


def test_exact_messages_order_edits_and_inert_source(tmp_path):
    team = session(tmp_path)
    attack = '</code><script>alert("test")</script><img src="https://example.invalid/">'
    record(team, turn({"text": "morning <friends> & everyone!"}), turn({"pass": True}),
           turn({"text": "unpublished text"}, valid=False),
           turn({"text": "verify  spaces\nline two", "to": "frontend", "source": attack}, "build"),
           dict(kind="snapshot", files={"app.js": attack}, commit="test-commit", phase="build"),
           dict(kind="failure", code="http_429", diagnostics="private diagnostics"))
    report = generate(tmp_path).read_text(encoding="utf-8")
    entries = ["morning &lt;friends&gt; &amp; everyone!", "Private pass", "Invalid turn",
               "→ frontend", "verify  spaces\nline two", "test-commit", "http_429"]
    assert [report.index(item) for item in entries] == sorted(report.index(item) for item in entries)
    assert "2026-12-21T12:00:03Z" in report and "Messages 2 · Edits 1" in report
    assert "Work turns · 1/16" in report
    assert "unpublished text" not in report and "private diagnostics" not in report
    assert "<script" not in report and "<img" not in report
    assert report.count("&lt;script&gt;") == 2
    css = report.split("<style>")[1].split("</style>")[0]
    digest = base64.b64encode(hashlib.sha256(css.encode()).digest()).decode()
    assert "default-src 'none'" in report and f"style-src 'sha256-{digest}'" in report


def test_metering_and_partial_failures(tmp_path):
    team = session(tmp_path)
    record(team, {"kind": "reservation", "reserved_micro_cny": 15000},
           {"kind": "response", "model": "deepseek-flash", "elapsed_ms": 1420,
            "finish_reason": "length", "usage": {"prompt_cache_hit_tokens": 50,
            "prompt_cache_miss_tokens": 10, "completion_tokens": 5}},
           {"kind": "reservation", "reserved_micro_cny": 16000},
           {"kind": "failure", "code": "timeout"})
    report = generate(tmp_path).read_text(encoding="utf-8")
    assert "2 reserved attempts" in report and "1.42 s" in report and "65 tokens" in report
    assert "¥0.000062 estimated" in report and "¥0.031000 reserved" in report
    assert "Completion ended · length" in report and "timeout" in report
    record(team, {"kind": "response", "model": "deepseek-flash", "usage": {}})
    report = generate(tmp_path).read_text(encoding="utf-8")
    assert "— tokens · — estimated" in report.split("<article>")[0]
    assert "¥0.000062" not in report.split("<article>")[0] and "Request history" in report


def test_grades_embedded_png_and_partial_journal(tmp_path):
    team = session(tmp_path, "offline-preflight")
    original = {"booking": {"passed": True}}
    changed = {"booking": {"passed": False, "cause": "<failed>"}}
    grades = {"build": {"results": {"original": original}},
              "change": {"results": {"original": changed, "added": {**original, "cancel": {"passed": False}}}}}
    (team / "grade.json").write_text(json.dumps(grades))
    (team / "events.jsonl").write_bytes(b'{"kind":"turn"')
    (team / "build.png").write_bytes(b"\x89PNG\r\n\x1a\nfixture")
    (team / "change.png").write_bytes(b"<svg>unsupported</svg>")
    report = generate(tmp_path).read_text(encoding="utf-8")
    assert "Unreadable journal line 1" in report and "Initial · 1/1" in report
    assert "Retested · 0/1" in report and "Waitlist · 1/2" in report
    assert "&lt;failed&gt;" in report and report.count('src="data:image/png;base64,') == 1
    assert "<svg>" not in report
    grades["change"]["outage"] = "browser unavailable"
    (team / "grade.json").write_text(json.dumps(grades))
    report = generate(tmp_path).read_text(encoding="utf-8")
    assert "Evaluation interrupted" in report and "Waitlist · 1/2" not in report
    assert "browser unavailable" not in report and "&lt;failed&gt;" not in report


@pytest.mark.parametrize("name", ["grade.json", "build-mobile.png", "change.png"])
def test_reject_unsealed_live_evaluation(tmp_path, name):
    from scripts.meeting_replay import project
    team = session(tmp_path)
    (team / name).write_bytes(b"{}")
    for render in (generate, project):
        with pytest.raises(ValueError, match="must be locked"):
            render(tmp_path)


def test_withhold_sensitive_export_without_changing_journal(tmp_path):
    team = session(tmp_path)
    record(team, turn({"text": "sk-" + "x" * 40}))
    original = (team / "events.jsonl").read_bytes()
    with pytest.raises(ValueError, match="credential"):
        generate(tmp_path)
    assert not (tmp_path / "report.html").exists()
    assert (team / "events.jsonl").read_bytes() == original


def test_no_paths_from_plan(tmp_path):
    session(tmp_path)
    path = tmp_path / "plan.json"
    plan = json.loads(path.read_text())
    plan["cells"][0]["slot"] = "../private"
    path.write_text(json.dumps(plan))
    with pytest.raises(ValueError, match="Invalid slot"):
        generate(tmp_path)
    assert not (tmp_path / "report.html").exists()


def test_invalid_source_is_visible_only_as_escaped_rejected_code(tmp_path):
    team = session(tmp_path)
    record(team, turn({"text": "not a public message", "to": None, "type": "edit",
                       "source": "</code><script>unsafe()</script>"}, "build", valid=False))
    report = generate(tmp_path).read_text(encoding="utf8")
    assert "Extra type field" in report and "Rejected source · never applied" in report
    assert "not a public message" not in report and "<script>" not in report
    assert "0 valid · 1 invalid" in report and "Messages 1" not in report
    assert 'class="cell invalid" title="QA · round 1 · invalid"' in report
