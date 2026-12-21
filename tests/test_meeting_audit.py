"""Authored screening controls. No participant records or inference."""
import json

from engine.meeting import cells, run_team, SEPARATOR
from engine.webstudy import encode
from providers.workshop import build_request
from scripts.meeting_audit import audit, screen


def note(text, role="qa", **kw):
    return dict(text=text, phase="build", role=role, **kw)


def test_screening_is_flagged_not_silently_deleted():
    messages = [note("I agree."), note("I agree."), note("I updated the reservation handlers for the form."),
                note("I updated the reservation handlers for the forms."),
                note("Please reject empty names before booking.", to="backend"),
                note("Please do not reject empty names before booking.", to="backend"),
                note("Who handles the visual alert?", to="design"),
                note("Reject empty names before booking.", role="backend", changed=True)]
    flags = screen(messages)
    assert "generic acknowledgement" in flags[0]["flags"]
    assert "exact repeat" in flags[1]["flags"]
    assert "progress words without new source" in flags[2]["flags"]
    assert {"near repeat", "repeated opening"} <= set(flags[3]["flags"])
    assert flags[4]["suggestion"] and flags[4]["candidates"] == [8]
    assert "possible reversal" in flags[5]["flags"]
    assert flags[6]["question"] and "no matching follow-up" in flags[6]["flags"]
    assert not flags[6]["later"]
    assert len(flags) == len(messages)


def test_unchanged_context_even_when_silent_or_rejected():
    records = []
    def respond(payload, cap):
        req = json.loads(payload)
        records.append({"kind": "reservation", "key": [len(records)], "request": build_request(payload, cap),
                        "request_sha256": str(len(records))})
        if req["phase"] == "prepare":
            return '{"pass":true}' if req["round"] == 1 else '{"text":"Hi"}'
        if req["role"] == "qa":
            return "invalid"
        source = "css" + SEPARATOR + "js" if req["role"] == "design" else "example"
        return encode(dict(to="qa", text="Inspect this file.", source=source))
    def journal(row):
        records.append(dict(kind="turn", utc="example", **json.loads(row)))
    run_team(next(c for c in cells(7) if c["department"] == "B"), respond, lambda *_: None, journal=journal)
    stats = audit(records, "B")
    assert not stats["mismatches"] and not stats["duplicate_slots"]
    assert len(stats["messages"]) == 16
    assert sum(m["changed"] for m in stats["messages"]) == 3
    last = records[-2]
    view = json.loads(last["request"]["messages"][1]["content"])
    view.update(board=[], conversation=[], files={})
    last["request"]["messages"][1]["content"] = encode(view)
    last["key"] = records[0]["key"]
    last["request_sha256"] = records[0]["request_sha256"]
    stats = audit(records, "B")
    assert len(stats["mismatches"]) == 3
    assert stats["duplicate_slots"] == stats["duplicate_prompts"] == 1
