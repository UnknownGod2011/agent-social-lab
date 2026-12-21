"""These check software, never the effect of conversation."""
from collections import Counter
from itertools import product
import json

import pytest

from engine.webstudy import (BRIEFS, CAPS, DEPARTMENTS, DEVELOPMENT, MODES, PILOT, ROLES,
                             STARTER, digest, instructions, parse, run_team, schedule)
from scripts.website_lab import git, prepare


def test_complete_balanced_plan_is_fresh_and_reproducible():
    assert list(DEPARTMENTS) == list("ABCD") and len(ROLES) == 4
    assert DEPARTMENTS["C"]["topic"] == DEPARTMENTS["D"]["topic"]
    assert DEPARTMENTS["B"]["style"] == DEPARTMENTS["C"]["style"] == "casual"
    assert DEPARTMENTS["D"]["style"] == "formal"
    assert DEVELOPMENT not in PILOT
    assert sorted(Counter(BRIEFS[b]["family"] for b in PILOT).values()) == [2, 2, 2]
    rows = schedule(17, development=False)
    assert len(rows) == len({r["slot"] for r in rows}) == 48
    assert rows == schedule(17, development=False) != schedule(18, development=False)
    assert {(r["brief"], r["mode"], r["department"]) for r in rows} == set(product(PILOT, MODES, DEPARTMENTS))
    for brief in PILOT:
        assert len({tuple(row["order"]) for row in rows if row["brief"] == brief}) == 1
    for brief in BRIEFS:
        divided = [instructions(brief, "split", who)[0] for who in ROLES]
        assert len(set(divided)) == 4
        assert all(instructions(brief, "shared", who) == divided for who in ROLES)


def test_no_early_reveal_no_other_role_card_and_same_formal_work():
    for cell in schedule(1, development=True):
        seen, snapshots = [], {}

        def inspect(payload, cap):
            view = json.loads(payload)
            phase = view["phase"]
            assert CAPS[phase] == cap
            seen.append(phase)
            assert all(key not in view for key in ("mode", "department", "slot", "seed", "score"))
            if phase == "prepare":
                assert set(view) == {"role", "phase", "round", "conversation", "topic", "instruction"}
                assert "workshop" not in payload and "reserve" not in payload
                return '{"text":"OK"}'
            assert len(view["conversation"]) == (0 if cell["department"] == "A" else 8)
            cards = BRIEFS[DEVELOPMENT]["change"]
            expected = [cards[r] for r in ROLES
                        if phase == "change" and (cell["mode"] == "shared" or r == view["role"])]
            assert view.get("change", []) == expected
            assert all((sentence in payload) == (sentence in expected) for sentence in cards.values())
            if len(view["board"]) == 0:
                assert view["files"] == STARTER
            return json.dumps(dict(text="Suggestion", to="qa", source=view["role"] + phase))

        trace = run_team(cell, inspect, snapshots.__setitem__)
        assert seen == ["prepare"] * (0 if cell["department"] == "A" else 8) + ["build"] * 8 + ["change"] * 8
        assert all(e["valid"] for e in trace["events"])
        assert len(trace["board"]) == 16
        for phase in ("build", "change"):
            for role, info in ROLES.items():
                assert snapshots[phase][info["file"]] == role + phase
        assert trace["final_files_sha256"] == digest(snapshots["change"])


@pytest.mark.parametrize("raw", ['{}', '{"text":"a","text":"b"}', '[]', '{"text":" "}',
                                 '{"text":"a","to":null,"source":3}', '{"text":"a","to":[],"source":null}',
                                 '{"text":"x","to":null,"source":"a","path":"other.js"}',
                                 r'{"text":"\ud800"}', '{"text":"x","to":null,"source":NaN}'])
def test_invalid_actions_cannot_write(raw):
    assert parse(raw, "build") is None
    assert parse(raw, "prepare") is None


def test_invalid_turn_not_replaced_and_transport_failures_propagate():
    cell = next(c for c in schedule(0, development=True) if c["department"] == "B")
    trace = run_team(cell, lambda *_: "broken", lambda *_: None)
    assert len(trace["events"]) == 24 and not any(e["valid"] for e in trace["events"])
    assert trace["board"] == trace["conversation"] == []
    assert trace["final_files_sha256"] == digest(STARTER)

    def failure(*args):
        raise TimeoutError

    with pytest.raises(TimeoutError):
        run_team(cell, failure, lambda *_: None)


def test_independent_git_history_no_remote_or_hidden_files(tmp_path):
    target = tmp_path / "new"
    data = prepare(target, 2, rehearse=True)
    assert data["kind"] == "scripted-development" and data["model_calls"] == 0
    assert len({cell["commits"]["starter"] for cell in data["cells"]}) == 1
    assert len(data["cells"]) == 8
    for cell in data["cells"]:
        repo = target / cell["slot"]
        assert git(repo, "remote") == git(repo, "status", "--porcelain") == ""
        assert git(repo, "rev-list", "--reverse", "HEAD").split() == list(cell["commits"].values())
        assert set(git(repo, "ls-files").split()) == set(STARTER)
        assert not (repo / ".git/objects/info/alternates").exists()
        trace = json.loads((target / "controller" / (repo.name + ".json")).read_text())
        assert digest(trace) == cell["trace_sha256"]
        assert digest({p: (repo / p).read_bytes().decode() for p in STARTER}) == trace["final_files_sha256"]
    (target / "w01-01/app.js").write_text("change")
    assert "change" != (target / "w01-02/app.js").read_text()
    with pytest.raises(FileExistsError):
        prepare(target, 2)
    with pytest.raises(ValueError):
        prepare(tmp_path / "blocked", 2, rehearse=True, pilot=True)


def test_malformed_unicode_is_preserved_and_non_text_is_a_transport_error():
    from engine.webstudy import encode
    cell = schedule(0, development=True)[0]
    raw = chr(0xd800)
    trace = run_team(cell, lambda *_: raw, lambda *_: None)
    assert digest(trace) == digest(json.loads(encode(trace).encode("utf-8")))
    assert all(e["raw"] == raw and not e["valid"] for e in trace["events"])
    with pytest.raises(TypeError, match="non-text"):
        run_team(cell, lambda *_: b'bad', lambda *_: None)


def test_audit_detects_modified_logs_and_dirty_workspaces(tmp_path):
    from scripts.audit_webstudy import audit
    target = tmp_path / "check"
    prepare(target, 11, rehearse=True)
    assert audit(target)["scripted_turns"] == {"build": 64, "change": 64, "prepare": 48}
    t = target / "controller/w01-01.json"
    saved = t.read_bytes()
    t.write_text("{}")
    with pytest.raises(ValueError, match="trace"):
        audit(target)
    t.write_bytes(saved)
    (target / "w01-01/style.css").write_text("unexpected")
    with pytest.raises(ValueError, match="dirty"):
        audit(target)


def test_timeout_retains_prior_turns_and_records_failure_without_provider_details():
    journal = []

    def respond(*args):
        if len(journal) == 9:
            raise TimeoutError("provider info must not be recorded")
        return '{"text":"note","source":null,"to":null}'

    cell = next(c for c in schedule(11, development=True) if c["department"] == "A")
    with pytest.raises(TimeoutError):
        run_team(cell, respond, lambda *_: None, journal=journal.append)
    assert len(journal) == 10 and all(json.loads(event)["valid"] for event in journal[:9])
    assert json.loads(journal[-1])["interruption"] == "TimeoutError"
    assert "provider info" not in journal[-1]


@pytest.mark.parametrize("redirect", ["gitfile", "commondir"])
def test_audit_rejects_shared_git_database(tmp_path, redirect):
    from scripts.audit_webstudy import audit
    target = tmp_path / "independent"
    prepare(target, 19)
    first, second = (target / name / ".git" for name in ("w01-01", "w01-02"))
    if redirect == "gitfile":
        first.rename(tmp_path / "original")
        first.write_text(f"gitdir: {second}\n")
    else:
        (first / "commondir").write_text(f"{second}\n")
    with pytest.raises(ValueError, match="Linked repository"):
        audit(target)


def test_office_chat_can_be_silent_and_keeps_only_spoken_words():
    cell = next(c for c in schedule(0, development=True) if c["department"] == "B")
    spoken = "  Tea?\n☕  "
    prompts = []

    def respond(payload, cap):
        view = json.loads(payload)
        if view["phase"] == "prepare":
            prompts.append(view)
            assert view["topic"] is None and "hobby" not in payload
            assert cap == 120
            if len(prompts) == 2:
                return json.dumps({"text": spoken})
            return '{"pass":true}'
        assert view["conversation"] == [{"role": cell["order"][1], "text": spoken}]
        return '{"text":"Read","to":null,"source":null}'

    trace = run_team(cell, respond, lambda *_: None)
    assert len(prompts) == 8 and prompts[1]["conversation"] == []
    assert all(e["valid"] for e in trace["events"])
    assert len(trace["board"]) == 16
    silent = run_team(cell, lambda *_: '{"pass":true}', lambda *_: None)
    assert silent["conversation"] == [] and len(silent["events"]) == 24
    assert [event["valid"] for event in silent["events"]] == [True] * 8 + [False] * 16
    for raw in ('{"pass":1}', '{"pass":false}', '{"pass":true,"text":"hidden"}'):
        assert parse(raw, "prepare", allow_pass=True) is None


def test_feedback_instructions_only_change_style_and_do_not_allow_a_pass():
    views = {}
    for team in ("C", "D"):
        cell = next(c for c in schedule(0, development=True) if c["department"] == team)
        seen = []
        def respond(payload, cap):
            seen.append(payload)
            return '{"pass":true}'
        trace = run_team(cell, respond, lambda *_: None)
        assert not any(e["valid"] for e in trace["events"])
        views[team] = seen
    assert "casual" in views["C"][0] and "formal" in views["D"][0]
    assert [v.replace("casual", "formal") for v in views["C"]] == views["D"]


def test_history_is_reproducible_from_the_authored_rehearsal(tmp_path):
    from pathlib import Path
    from scripts.audit_webstudy import workshop_history
    saved = Path(__file__).resolve().parents[1] / "research/validation/workshop-history.json"
    archive = json.loads(saved.read_text(encoding="utf-8"))
    prepare(tmp_path / "fresh", archive["seed"], rehearse=True)
    assert workshop_history(tmp_path / "fresh") == archive
    assert {(row["team"], row["mode"]) for row in archive["slots"]} == set(product("ABCD", MODES))
    for row in archive["slots"]:
        turns = archive["conversations"][row["conversation"]]
        assert len(turns) == (16 if row["team"] == "A" else 24)
        assert sum(bool(turn["edited"]) for turn in turns) > 0


def test_history_preserves_spoken_text_without_publishing_raw_replies():
    from scripts.audit_webstudy import public_turns
    words = "  First\n <b>reply</b> → 我  "
    cell = next(c for c in schedule(0, development=True) if c["department"] == "B")
    replies = iter(['{"pass":true}', 'broken secret', json.dumps({"text": words})] + ['{"pass":true}'] * 5)
    work = json.dumps({"text": words, "to": "qa", "source": "private content"})
    trace = run_team(cell, lambda *_: next(replies, work), lambda *_: None)
    shown = list(public_turns(trace["events"]))
    assert [row["status"] for row in shown[:3]] == ["pass", "invalid", "posted"]
    assert shown[0]["text"] is None and shown[1]["text"] is None
    assert shown[2]["text"] == shown[8]["text"] == words
    assert shown[8]["to"] == "qa"
    assert shown[8]["edited"] == "style.css" and shown[12]["edited"] is None
    assert all(x not in json.dumps(shown) for x in ("private content", "secret", "raw", "source"))


def test_silent_break_and_immediate_start_send_identical_coding_prompts():
    def collect(team):
        cell = next(c for c in schedule(1, development=True)
                    if c["department"] == team and c["mode"] == "split")
        prompts = []

        def respond(payload, cap):
            if json.loads(payload)["phase"] == "prepare":
                return '{"pass":true}'
            prompts.append(payload)
            return "invalid" if len(prompts) == 3 else '{"text":"OK","to":null,"source":null}'

        run_team(cell, respond, lambda *_: None)
        return prompts
    work, quiet = collect("A"), collect("B")
    assert len(work) == len(quiet) == 16
    assert json.loads(work[4])["board"][-1]["turn"] == 4
    assert work == quiet
