"""Authored callback checks. No generated code is executed."""
from hashlib import sha256
import json

import pytest

from engine import meeting, webstudy


def test_archived_protocol_prompts_unchanged():
    # Captured before adding the work format, on 280adbbd, including all role views.
    prompts = []

    def respond(payload, cap):
        view = json.loads(payload)
        prompts.append([payload, cap])
        if view["phase"] == "prepare":
            return '{"text":"Hello!"}'
        return webstudy.encode(dict(text="Ready.", to=None, source=view["role"] + view["phase"]))

    for cell in webstudy.schedule(1512, development=True):
        webstudy.run_team(cell, respond, lambda *_: None)
    assert webstudy.digest(prompts) == "0f1cf1274c7521228cba801663ae7e840065686487c0466fa7db7146032cf42d"


def test_matching_views_journal_and_bundles():
    cells = meeting.cells(1512)
    assert cells == [c for c in webstudy.schedule(1512, development=True) if c["mode"] == "split"]
    assert sorted(c["department"] for c in cells) == list("ABCD")
    teams = {}
    for cell in cells:
        prompts, journal, saved = [], [], {}

        def respond(payload, cap):
            view = json.loads(payload)
            phase, role = view["phase"], view["role"]
            prompts.append((payload, cap))
            assert not {"department", "mode", "slot", "seed", "score"} & view.keys()
            if phase == "prepare":
                assert "interface" not in view and "workshop" not in payload
                assert cap == 120
                return '{"pass":true}' if view["topic"] is None else '{"text":"Hello!"}'
            assert cap == 2500
            assert view["job"] == meeting.JOBS[role]
            assert view["owned_file"] == next(r["file"] for r in view["team"] if r["id"] == role)
            if phase == "build":
                assert not saved and "change" not in view
                assert not any(clue in payload.lower() for clue in ("waitlist", "queue", "waiting", "promot"))
            else:
                assert list(saved) == ["build"]
                assert view["change"] == webstudy.instructions("waitlist", "split", role)
            if view["round"] == 2:
                assert any(note["role"] == "qa" for note in view["board"])
                assert view["files"]["view.js"].startswith("view")
                assert view["files"]["app.js"].startswith("frontend")
            code = role + phase
            if role == "design":
                code += view["separator"] + "view" + phase
            return webstudy.encode(dict(source=code, text="  Exact\n✓  ", to="qa"))

        trace = meeting.run_team(cell, respond, saved.__setitem__, journal=journal.append)
        assert trace["events"] == [json.loads(row) for row in journal]
        assert len(prompts) == len(journal) == (16 if cell["department"] == "A" else 24)
        for event, (payload, cap) in zip(trace["events"], prompts):
            assert event["prompt_sha256"] == sha256(payload.encode()).hexdigest()
            assert event["cap"] == cap and event["valid"]
        assert [note["turn"] for note in trace["board"]] == list(range(1, 17))
        assert all(n["text"] == "  Exact\n✓  " and n["to"] == "qa" for n in trace["board"])
        teams[cell["department"]] = prompts[-16:]
        for phase in ("build", "change"):
            assert saved[phase] == {
                **webstudy.STARTER, "style.css": "design" + phase,
                "app.js": f"view{phase}\n;\nfrontend{phase}", "rules.js": "backend" + phase,
                "checks.js": "qa" + phase,
            }
            assert trace["sources"][phase]["view.js"] == "view" + phase
            assert trace["sources"][phase]["app.js"] == "frontend" + phase
        assert trace["final_files_sha256"] == webstudy.digest(saved["change"])
    assert teams["A"] == teams["B"]
    assert teams["C"] == teams["D"]


def test_invalid_design_and_oversize_bundle_consume_turns():
    cell = next(c for c in meeting.cells(1512) if c["department"] == "A")
    saved, journal = {}, []
    design = iter(["missing", "a\n/* VIEW.JS */\n/* VIEW.JS */\nb", " " + meeting.SEPARATOR + "x",
                   "css" + meeting.SEPARATOR + "view"])
    frontend = iter([None, None, None, "😀" * 18000])

    def respond(payload, cap):
        role = json.loads(payload)["role"]
        source = next(design) if role == "design" else next(frontend) if role == "frontend" else None
        return json.dumps(dict(text="test", source=source, to=None), ensure_ascii=False)

    trace = meeting.run_team(cell, respond, saved.__setitem__, journal=journal.append)
    invalid = [e for e in trace["events"] if not e["valid"]]
    assert len(journal) == 16 and len(trace["board"]) == 12
    assert [e["role"] for e in invalid] == ["design"] * 3 + ["frontend"]
    assert json.loads(invalid[-1]["raw"])["source"] == "😀" * 18000
    assert saved["build"] == webstudy.STARTER
    assert saved["change"]["style.css"] == "css"
    assert trace["sources"]["change"]["app.js"] == ""


def test_reject_other_cells_and_journal_actual_interruption():
    cell = next(c for c in meeting.cells(1512) if c["department"] == "A")
    journal = []

    def stop(payload, cap):
        raise TimeoutError(payload)

    for change in ({"brief": "holds"}, {"mode": "shared"}):
        with pytest.raises(ValueError, match="split workshop"):
            meeting.run_team({**cell, **change}, stop, lambda *_: None)
    with pytest.raises(TimeoutError) as exc:
        meeting.run_team(cell, stop, lambda *_: None, journal=journal.append)
    assert len(journal) == 1
    row = json.loads(journal[0])
    assert row["interruption"] == "TimeoutError" and "raw" not in row
    assert row["prompt_sha256"] == sha256(exc.value.args[0].encode()).hexdigest()
