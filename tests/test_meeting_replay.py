"""No provider, generated websites or private records are needed for these checks."""
import base64
import hashlib
import json
import re

import pytest

from engine.meeting import SEPARATOR, cells
from engine.webstudy import STARTER, digest, encode
from scripts.meeting_replay import generate, project


def fixture(root):
    schedule = cells(1512)
    data = dict(cells=schedule, start_utc="2026-12-21T10:00:00Z", seed=1512,
                limit_micro_cny=10_000_000, model="deepseek-flash", kind="offline-preflight")
    (root / "plan.json").write_text(encode(data))
    for cell in schedule:
        team = root / cell["slot"]
        team.mkdir()
        rows = []

        def add(kind, **fields):
            rows.append(dict(kind=kind, utc=f"2026-12-21T10:00:{len(rows):02}.123456Z", **fields))

        def turn(role, phase, obj, valid=True):
            add("reservation", request={"messages": ["PRIVATE_REQUEST"]}, reserved_micro_cny=1000)
            add("response", raw="RAW_RESPONSE", reasoning_content="PRIVATE_REASONING",
                model=data["model"], usage=dict(prompt_tokens=100, completion_tokens=20, total_tokens=120,
                prompt_cache_hit_tokens=50, prompt_cache_miss_tokens=50), elapsed_ms=350, finish_reason="stop")
            add("turn", raw=encode(obj), valid=valid, phase=phase, role=role, round=1)

        def save(phase):
            add("snapshot", phase=phase, files=STARTER, sha256=digest(STARTER), commit="test-checkpoint")

        if cell["department"] == "B":
            turn("design", "prepare", {"pass": True})
        if cell["department"] != "A":
            turn("frontend", "prepare", {"text": "Warm-up marker with two  spaces.\nSecond line."})
        turn("design", "build", dict(text="Render marker", to="frontend", source="CSS marker"+SEPARATOR+"View marker"))
        turn("frontend", "build", dict(text="Wiring the controls", to=None, source="First file marker\n"))
        turn("frontend", "build", dict(text="PRIVATE_INVALID_NOTE", to=None,
            source="Rejected marker", type="unexpected"), False)
        turn("qa", "build", dict(text="Where is the new control?", to="frontend", source=None))
        save("build")
        turn("frontend", "change", dict(text="Review the update", to="qa", source="Revised file marker\n"))
        turn("qa", "change", dict(text="</script><img src=x> 🚲 @script@", to=None, source=None))
        save("change")
        (team / "events.jsonl").write_text("\n".join(map(encode, rows)) + "\n")
        (team / "grade.json").write_text(encode({
            "build": {"results": {"original": {"reservation": {"passed": True}}}},
            "change": {"results": {"added": {"queue": {"passed": False, "cause": "marker only"}}},
                       "outage": "PRIVATE_LOG"},
        }))
    return schedule


def test_static_private_projection_and_csp(tmp_path):
    fixture(tmp_path)
    output = generate(tmp_path)
    assert output.name == "replay.html"
    html = output.read_text(encoding="utf8")
    for private in ("PRIVATE_REQUEST", "RAW_RESPONSE", "PRIVATE_REASONING", "PRIVATE_INVALID_NOTE",
                    "PRIVATE_LOG", "</script><img", "innerHTML", "eval(", "srcdoc"):
        assert private not in html
    assert "default-src 'none'" in html and "connect-src" not in html
    for element in ("style", "script"):
        contents = html.split("<"+element+">")[1].split("</"+element+">")[0]
        token = base64.b64encode(hashlib.sha256(contents.encode()).digest()).decode()
        assert f"sha256-{token}" in html
    record = json.loads(re.search(r'<script id="data"[^>]*>(.*?)</script>', html).group(1))
    assert record["teams"]["A"]["events"][-2]["text"] == "</script><img src=x> 🚲 @script@"
    assert record["teams"]["B"]["events"][0]["type"] == "pass"
    assert record["teams"]["B"]["events"][1]["text"] == "Warm-up marker with two  spaces.\nSecond line."
    assert record["totals"]["cost"] is None
    assert generate(tmp_path).read_text(encoding="utf8") == html


def test_attachment_order_acceptance_and_diff(tmp_path):
    fixture(tmp_path)
    data = project(tmp_path)
    assert list(data["teams"]) == list("ABCD")
    a = data["teams"]["A"]
    note, original, rejected, qa, checkpoint, replacement = a["events"][:6]
    assert note["to"] == "frontend" and note["files"] == {"style.css": "CSS marker", "view.js": "View marker"}
    assert original["files"] == {"app.js": "First file marker\n"}
    assert "text" not in rejected and rejected["rejected"] == "Rejected marker"
    assert qa["type"] == "note" and checkpoint["phase"] == "build"
    patch = replacement["changes"]["app.js"]
    assert "-First file marker\n+Revised file marker\n" in patch and "Rejected marker" not in patch
    assert a["reviews"]["change"]["interrupted"] and not a["reviews"]["change"]["images"]


def test_an_incomplete_history_is_playable_and_never_claims_results(tmp_path):
    schedule = fixture(tmp_path)
    folder = tmp_path / schedule[0]["slot"]
    (folder / "events.jsonl").write_text("{partial")
    (folder / "grade.json").write_text("{}")
    assert generate(tmp_path).is_file()
    team = project(tmp_path)["teams"][schedule[0]["department"]]
    assert team["events"] == [] and team["warnings"] and team["reviews"]["change"]["checks"] == []


def test_refuse_unexpected_slot_or_altered_tree(tmp_path):
    schedule = fixture(tmp_path)
    folder = tmp_path / schedule[0]["slot"]
    journal = folder / "events.jsonl"
    journal.write_text(journal.read_text().replace(digest(STARTER), "wrong"))
    with pytest.raises(ValueError, match="snapshot"):
        generate(tmp_path)
    plan = tmp_path / "plan.json"
    plan.write_text(plan.read_text().replace(schedule[0]["slot"], "../outside"))
    with pytest.raises(ValueError, match="slot"):
        generate(tmp_path)


def test_local_evidence_links_images_and_exploratory_checks(tmp_path):
    first = fixture(tmp_path)[0]
    folder = tmp_path / first["slot"]
    (folder / "change.png").write_bytes(b"<svg>invalid capture</svg>")
    (folder / "change-mobile.png").write_bytes(b"\x89PNG\r\n\x1a\nfixture")
    path = folder / "grade.json"
    grade = json.loads(path.read_bytes())
    grade["change"]["exploratory"] = dict(upgrade={"passed": None, "blocked": "Initial reservation failed"},
                                           mobile={"width": 390, "height": 844, "overflowPx": 30})
    path.write_text(encode(grade))
    for name in ("index", "report", "analysis"):
        (tmp_path / (name + ".html")).touch()
    record = project(tmp_path)
    assert record["links"] == ["index", "report", "analysis"]
    review = record["teams"][first["department"]]["reviews"]["change"]
    assert set(review["images"]) == {"mobile"}
    assert review["extra"]["upgrade"]["blocked"] == "Initial reservation failed"
    assert review["extra"]["mobile"]["overflowPx"] == 30
    assert all(check["group"] == "added" for check in review["checks"])


def test_credential_pattern_prevents_export(tmp_path):
    fixture(tmp_path)
    path = tmp_path / "plan.json"
    path.write_text(path.read_text().replace("deepseek-flash", "sk-" + "x" * 40))
    with pytest.raises(ValueError, match="Potential credential"):
        generate(tmp_path)
    assert not (tmp_path / "replay.html").exists()
