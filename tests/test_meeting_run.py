"""No network, secrets or application code. Exercise controller bookkeeping only."""
import json
from pathlib import Path
from threading import Event

import pytest

from engine.meeting import cells
from engine.webstudy import encode
from providers.workshop import WorkshopError
from scripts.meeting_run import Budget, Window, execute, replay, slots
from scripts.meeting_report import generate


class Clock:
    def now(self):
        return 0

    def open(self, phase, stop):
        return 1

    def check(self, hi, stop):
        pass


def marker(body):
    req = json.loads(body["messages"][1]["content"])
    prep = req["phase"] == "prepare"
    finish = "stop"
    if prep:
        reply = {"pass": True} if req["topic"] is None else {"text": "x"*480}
    else:
        assert len(req.get("change", [])) == int(req["phase"] == "change")
        if req["phase"] == "change" and req["role"] == "frontend":
            finish = "length"
        reply = {"text": "test marker", "to": None, "source": None if req["role"] == "design" else "/* marker */"}
    counts = dict(prompt_tokens=10, completion_tokens=5, total_tokens=15,
                  prompt_cache_miss_tokens=10, prompt_cache_hit_tokens=0)
    return dict(model=body["model"], finish_reason=finish, raw=encode(reply), usage=counts)


def test_reservation():
    plan = cells(1512)
    assert len(slots(plan)) == 88
    assert sum(slots(plan).values()) == 9_888_256
    for bad in (9_888_255, 10_000_001, float("nan")):
        with pytest.raises(ValueError):
            Budget(plan, bad)
    meter = Budget(plan, 10_000_000)
    view = dict(phase="build", role="design", round=1)
    def send(cap=2500, **extra):
        meter.reserve(plan[0]["slot"], encode({**view, **extra}), cap, lambda *a, **kw: None)
    with pytest.raises(WorkshopError, match="input_limit"):
        send(source="a"*64000)
    with pytest.raises(WorkshopError, match="settings_changed"):
        send(2499)
    send()
    with pytest.raises(WorkshopError, match="dispatch_blocked"):
        send()
    assert meter.left == 10_000_000 - 146464


def test_deadline():
    clock, stop = Window(0), Event()
    for second, phase, hi in [(-1, "prepare", 0), (0, "build", 3600), (3600, "change", 7200)]:
        clock.now = lambda: second
        assert clock.open(phase, stop) == hi
        clock.now = lambda: hi
        with pytest.raises(WorkshopError, match="phase_expired"):
            clock.check(hi, stop)
    stop.set()
    with pytest.raises(WorkshopError, match="batch_halted"):
        clock.open("change", stop)


def test_replay(tmp_path):
    out = tmp_path / "checks"
    args = dict(seed=1512, start=1, limit=10_000_000, send=marker, clock=Clock())
    assert execute(out, **args) == [True] * 4
    assert len(replay(out)) == 4
    generate(out)
    with pytest.raises(FileExistsError):
        execute(out, **args)
    journal = out / "w01-05" / "events.jsonl"
    rows = [json.loads(row) for row in journal.read_text().splitlines()]
    assert sum(row["kind"] == "turn" and not row["valid"] for row in rows) == 2
    assert all("utc" in row for row in rows)
    assert json.loads((journal.parent / "trace.json").read_bytes())["conversation"] == []
    rows[0]["reserved_micro_cny"] -= 1
    journal.write_text("\n".join(map(encode, rows)), encoding="utf8")
    with pytest.raises(ValueError, match="reservation"):
        replay(out)


def test_uncertain_charge(tmp_path):
    out = tmp_path / "interrupted"
    def interrupt(_):
        raise WorkshopError("timeout")
    assert not any(execute(out, seed=1512, limit=10_000_000, start=1, send=interrupt, clock=Clock()))
    rows = [json.loads(row) for stream in out.glob("*/events.jsonl") for row in stream.read_text().splitlines()]
    assert sum(row["kind"] == "failure" for row in rows) == 4
    assert sum(row.get("reserved_micro_cny", 0) for row in rows) > 0
    assert not any(row["kind"] == "response" for row in rows)
    with pytest.raises(ValueError):
        replay(out)


def test_exact_common_checkpoint_only(tmp_path):
    import hashlib
    from scripts.meeting_run import continue_midpoint
    from scripts.website_lab import git

    root = tmp_path / "checkpoint"
    assert all(execute(root, seed=1512, start=1, limit=10_000_000, send=marker, clock=Clock()))
    # Use only a new temp fixture. Rebuild its prefix from the pre-change boundary.
    previous = {}
    (root / "outcome.json").unlink()
    for journal in root.glob("*/events.jsonl"):
        folder = journal.parent
        (folder / "trace.json").unlink()
        lines = journal.read_bytes().splitlines(keepends=True)
        end = next(i for i, line in enumerate(lines) if json.loads(line)["kind"] == "snapshot")
        previous[journal] = b"".join(lines[:end+1])
        journal.write_bytes(previous[journal])
        git(folder / "source", "checkout", "-q", "--detach", "HEAD~1")
    hashes = {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in [root / "plan.json", *previous]}
    bodies = []
    def send(body):
        bodies.append(body)
        assert json.loads(body["messages"][1]["content"])["phase"] == "change"
        return marker(body)
    with pytest.raises(ValueError, match="Checkpoint"):
        continue_midpoint(root, send, expected_hashes={}, clock=Clock())
    first = next(iter(previous))
    first.write_bytes(previous[first] + b'{"kind":"reservation"}\n')
    with pytest.raises(ValueError, match="Unresolved"):
        continue_midpoint(root, send, expected_hashes=hashes, clock=Clock())
    first.write_bytes(previous[first])
    assert not bodies
    assert all(continue_midpoint(root, send, expected_hashes=hashes, clock=Clock()))
    assert all(p.read_bytes().startswith(old) for p, old in previous.items())
    assert len(replay(root)) == 4
    with pytest.raises(ValueError, match="completed"):
        continue_midpoint(root, send, expected_hashes=hashes, clock=Clock())
    assert len(bodies) == 32


def test_verify_independent_grade():
    import hashlib
    from scripts.meeting_blind import verify_grade
    files = {k: "☃" for k in ("index.html", "app.js", "rules.js", "style.css")}
    raw = json.dumps(list(files.items()), separators=(",", ":"), ensure_ascii=False).encode()
    original = {k: {"passed": True} for k in ("reservation", "cancellation", "capacity")}
    added = {k: {"passed": k != "empty"} for k in ("queue", "promotion", "refresh", "duplicates", "empty")}
    row = dict(digest=hashlib.sha256(raw).hexdigest(), results=dict(original=original, added=added), score=80)
    verify_grade(row, "change", files)
    with pytest.raises(ValueError, match="Wrong build"):
        verify_grade(row, "change", {**files, "rules.js": ""})
    with pytest.raises(ValueError, match="disagree"):
        verify_grade({**row, "score": 100}, "change", files)


def test_blinding_and_lock(tmp_path, monkeypatch):
    from scripts.meeting_blind import prepare, lock, reveal, verify_copies
    from scripts.meeting_analysis import measure, analyze
    root = tmp_path / "private"
    execute(root, seed=1512, start=1, limit=10_000_000, send=marker, clock=Clock())
    target = prepare(root)
    assert len(list(target.iterdir())) == 4
    for packet in target.iterdir():
        assert len(packet.name) == 16
        lines = (packet / "events.jsonl").read_bytes().splitlines()
        assert all(set(json.loads(line)) == {"phase", "kind", "files"} for line in lines)
        assert len(lines) == 2
        (packet / "grade.json").write_text(json.dumps({phase: {"outage": "fixture"}
                                                       for phase in ("build", "change")}))
    with pytest.raises(FileNotFoundError):
        reveal(root)
    report = target / "review.md"
    report.write_text("fixture")
    lock(root)
    report.write_text("modified")
    with pytest.raises(ValueError, match="changed after lock"):
        reveal(root)
    report.write_text("fixture")
    keymap = tmp_path / "private-keymap.json"
    before = keymap.read_bytes()
    keymap.write_bytes(before + b" ")
    with pytest.raises(ValueError, match="mapping changed"):
        reveal(root)
    keymap.write_bytes(before)
    reveal(root)
    assert len(list(root.glob("*/grade.json"))) == 4
    with monkeypatch.context() as m:
        m.chdir(tmp_path)
        verify_copies(Path("private"))
    stale = root / cells(1512)[0]["slot"] / "change-mobile.png"
    stale.write_bytes(b"unexpected image")
    with pytest.raises(ValueError, match="copy mismatch"):
        verify_copies(root)
    stale.unlink()
    grade = stale.with_name("grade.json")
    recorded = grade.read_bytes()
    grade.write_bytes(b"{}")
    with pytest.raises(ValueError, match="copy mismatch"):
        verify_copies(root)
    grade.write_bytes(recorded)
    with pytest.raises(ValueError, match="Live plans"):
        analyze(root)
    for cell in cells(1512):
        path = root / cell["slot"] / "events.jsonl"
        rows = [json.loads(x) for x in path.read_bytes().splitlines()]
        result = measure(rows, cell["department"], {})
        assert not result["mismatches"]
        assert result["phases"]["build"]["valid"] == 8
        assert result["phases"]["change"]["validation"] == {"accepted": 6, "length": 2}
        assert result["metering"]["tokens"] == (240 if cell["department"] == "A" else 360)
