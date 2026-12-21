"""Private exploratory workshop. Only an exact, sealed common midpoint can be continued."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
from pathlib import Path
from threading import Event, Lock
import time

from engine import meeting
from engine.webstudy import CAPS, STARTER, Incomplete, digest, encode
from providers.workshop import WorkshopError, build_request, _counts
from scripts.website_lab import git, snapshot

# Integer millionths of CNY. Reserve uncached peak rates even for interrupted calls.
INPUT = {"prepare": 10240, "build": 63232, "change": 63232}
MODEL = "deepseek-flash"


def slots(cells):
    return {(c["slot"], phase, cycle, role): 2 * INPUT[phase] + 8 * CAPS[phase]
            for c in cells for phase in INPUT if phase != "prepare" or c["department"] != "A"
            for cycle in (1, 2) for role in c["order"]}


def utc():
    return datetime.now(timezone.utc).isoformat()


def persist(stream, row):
    stream.write(encode(row) + "\n")
    stream.flush()
    os.fsync(stream.fileno())


def write(path, row):
    with path.open("x", encoding="utf8") as stream:
        persist(stream, row)


class Budget:
    def __init__(self, cells, limit):
        self.unused = slots(cells)
        if type(limit) is not int or not sum(self.unused.values()) <= limit <= 10_000_000:
            raise ValueError("Outside approved single-run ceiling")
        self.lock = Lock()
        self.stop = Event()
        self.left = limit

    def reserve(self, slot, payload, cap, log):
        view = json.loads(payload)
        phase = view["phase"]
        key = slot, phase, view["round"], view["role"]
        body = build_request(payload, cap)
        # ASCII role view. Reject oversized requests whole, including framing allowance.
        if len(encode(body).encode()) + 2048 > INPUT[phase]:
            raise WorkshopError("input_limit")
        with self.lock:
            if self.stop.is_set() or key not in self.unused or self.unused[key] > self.left:
                raise WorkshopError("dispatch_blocked")
            if body["model"] != MODEL or body["max_tokens"] != CAPS[phase]:
                raise WorkshopError("settings_changed")
            amount = self.unused.pop(key)
            self.left -= amount
            log("reservation", key=list(key), reserved_micro_cny=amount, request=body, request_sha256=digest(body))
        return body


class Window:
    """Preparation precedes a common two-hour coding clock. No padding after last turn."""
    def __init__(self, start):
        self.start = start
        self.offset = time.time() - time.monotonic()

    def now(self):
        return max(time.time(), time.monotonic() + self.offset) - self.start

    def open(self, phase, stop):
        lo, hi = {"prepare": (-600, 0), "build": (0, 3600), "change": (3600, 7200)}[phase]
        while self.now() < lo and not stop.is_set():
            stop.wait(min(2, max(0, lo - self.now())))
        self.check(hi, stop)
        return hi

    def check(self, hi, stop):
        if stop.is_set():
            raise WorkshopError("batch_halted")
        if self.now() >= hi:
            raise WorkshopError("phase_expired")


def visible(response):
    return response["raw"] if response["finish_reason"] == "stop" else Incomplete(response["raw"])


def run_lane(cell, folder, budget, clock, send, *, prefix=None):
    slot = cell["slot"]
    repo = folder / "source"
    with (folder / "events.jsonl").open("a" if prefix else "x", encoding="utf8") as stream:
        replayed = iter(prefix or ())

        def log(kind, **data):
            persist(stream, dict(kind=kind, utc=utc(), seconds=round(clock.now(), 3), **data))

        def respond(payload, cap):
            phase = json.loads(payload)["phase"]
            if prefix and phase != "change":
                body, response = next(replayed)
                if build_request(payload, cap) != body:
                    raise ValueError("Changed prefix")
                return visible(response)
            hi = clock.open(phase, budget.stop)
            body = budget.reserve(slot, payload, cap, log)
            clock.check(hi, budget.stop)
            then = time.monotonic()
            response = send(body)
            log("response", elapsed_ms=round(1000*(time.monotonic()-then)), **response)
            usage = response["usage"]
            if (response["model"] != MODEL or not 0 < usage["prompt_tokens"] <= INPUT[phase]
                    or not 0 <= usage["completion_tokens"] <= cap):
                raise WorkshopError("model_or_usage_drift")
            clock.check(hi, budget.stop)
            return visible(response)

        def save(phase, files):
            if prefix and phase == "build":
                if next(replayed, None) is not None:
                    raise ValueError("Unconsumed prefix")
                return
            commit = snapshot(repo, phase, files)
            log("snapshot", phase=phase, commit=commit, files=files, sha256=digest(files))

        def journal(row):
            event = json.loads(row)
            if not prefix or event["phase"] == "change":
                log("turn", **event)

        try:
            trace = meeting.run_team(cell, respond, save, journal=journal)
            write(folder / "trace.json", trace)
            log("complete", trace_sha256=digest(trace))
            return True
        except Exception as exc:
            code = exc.code if isinstance(exc, WorkshopError) else type(exc).__name__
            # Slot-local size and timing failures are distinct from accounting/transport failures.
            if code not in {"input_limit", "phase_expired"}:
                budget.stop.set()
            log("failure", code=code)
            return False


def execute(root: Path, *, seed, limit, start, send, live=False, clock=None):
    """Only the private caller can supply a transport. A partial directory is never reused."""
    cells = meeting.cells(seed)
    budget = Budget(cells, limit)
    if len(cells) != 4 or len(budget.unused) != 88:
        raise ValueError("Unexpected workshop shape")
    if live and (clock is not None or not 0 < start - time.time() <= 600):
        raise ValueError("Expected a future wall clock within ten minutes")
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    write(root / "plan.json", dict(cells=cells, seed=seed, protocol=meeting.VERSION, model=MODEL,
          kind="exploratory-live" if live else "offline-preflight", starter_sha256=digest(STARTER),
          start_utc=datetime.fromtimestamp(start, timezone.utc).isoformat(), limit_micro_cny=limit,
          input_caps=INPUT, output_caps=CAPS, peak_reservation=sum(budget.unused.values())))
    starters = set()
    for cell in cells:
        repo = root / cell["slot"] / "source"
        repo.mkdir(parents=True)
        git(repo, "init", "-q", "--template=", "--object-format=sha1", "-b", "main")
        starters.add(snapshot(repo, "starter", STARTER))
    if len(starters) != 1:
        raise RuntimeError("Unmatched starter")
    return _finish(root, cells, budget, clock or Window(start), send, limit)


def _finish(root, cells, budget, clock, send, limit, prefixes=None):
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(run_lane, cell, root / cell["slot"], budget, clock, send,
                            prefix=prefixes[cell["slot"]] if prefixes else None)
                for cell in cells]
        completed = [job.result() for job in jobs]
    write(root / "outcome.json", dict(completed=completed, remaining_slots=len(budget.unused),
                                     reserved_micro_cny=limit-budget.left, ended=utc()))
    return completed


class _Sealed(Exception):
    """Stop dry replay at the initial snapshot without exposing the change."""


def replay(root, *, midpoint=False):
    """Verify saved prompts, messages, editable sources and both Git trees without a provider."""
    plan = json.loads((root / "plan.json").read_text())
    if plan["cells"] != meeting.cells(plan["seed"]) or plan["starter_sha256"] != digest(STARTER):
        raise ValueError("Plan mismatch")
    budget = Budget(plan["cells"], plan["limit_micro_cny"])
    if (plan["input_caps"] != INPUT or plan["output_caps"] != CAPS or plan["model"] != MODEL
            or plan["peak_reservation"] != sum(budget.unused.values()) or plan["protocol"] != meeting.VERSION):
        raise ValueError("Plan limits mismatch")
    verified, prefixes = [], {}
    for cell in plan["cells"]:
        folder = root / cell["slot"]
        history = []
        if midpoint and ((folder / "trace.json").exists() or (root / "outcome.json").exists()):
            raise ValueError("Already completed")
        entries = iter(json.loads(row) for row in (folder / "events.jsonl").read_text().splitlines())

        def take(kind, **expected):
            row = next(entries, None)
            if not row or row["kind"] != kind or any(row.get(k) != v for k, v in expected.items()):
                raise ValueError(f"Replay mismatch at {kind}")
            return row

        def respond(payload, cap):
            body = budget.reserve(cell["slot"], payload, cap, take)
            row = take("response", model=MODEL)
            usage = _counts(row.get("usage"))
            if (usage["completion_tokens"] > cap or not 0 < usage["prompt_tokens"] <= INPUT[json.loads(payload)["phase"]]
                    or row["finish_reason"] not in {"stop", "length", "content_filter"}):
                raise ValueError("Invalid metering")
            history.append((body, row))
            return visible(row)

        def save(phase, files):
            row = take("snapshot", phase=phase, files=files, sha256=digest(files))
            revision = "HEAD~1" if phase == "build" and not midpoint else "HEAD"
            if row["commit"] != git(folder / "source", "rev-parse", revision):
                raise ValueError("Git revision mismatch")
            for name, source in files.items():
                if git(folder / "source", "rev-parse", revision + ":" + name) != git_blob(source):
                    raise ValueError("Source mismatch")
            if midpoint:
                if next(entries, None) or git(folder / "source", "status", "--porcelain"):
                    raise ValueError("Unresolved attempt or changed files")
                raise _Sealed

        def compare(row):
            event = json.loads(row)
            if "interruption" not in event:
                take("turn", **event)

        try:
            trace = meeting.run_team(cell, respond, save, journal=compare)
        except _Sealed:
            prefixes[cell["slot"]] = history
            continue
        take("complete", trace_sha256=digest(trace))
        if next(entries, None) or trace != json.loads((folder / "trace.json").read_text()):
            raise ValueError("Trace mismatch")
        verified.append(cell["slot"])
    if midpoint:
        if len(prefixes) != 4 or len(budget.unused) != 32 or any(key[1] != "change" for key in budget.unused):
            raise ValueError("Expected exactly four sealed builds")
        return plan, budget, prefixes
    end = json.loads((root / "outcome.json").read_bytes())
    if (budget.unused or end["completed"] != [True]*4 or end["remaining_slots"] != 0
            or end["reserved_micro_cny"] != plan["limit_micro_cny"]-budget.left):
        raise ValueError("Outcome mismatch")
    return verified


def continue_midpoint(root, send, *, expected_hashes, clock=None):
    """Restore the same run before the scheduled change. No retries, no new work slots."""
    from hashlib import sha256
    plan, budget, prefixes = replay(root, midpoint=True)
    if plan["kind"] == "exploratory-live" and clock is not None:
        raise ValueError("Real clock required")
    clock = clock or Window(datetime.fromisoformat(plan["start_utc"]).timestamp())
    paths = [root / "plan.json", *(root / slot / "events.jsonl" for slot in prefixes)]

    def verify():
        hashes = {p.relative_to(root).as_posix(): sha256(p.read_bytes()).hexdigest() for p in paths}
        if hashes != expected_hashes:
            raise ValueError("Checkpoint changed")

    verify()
    clock.open("change", budget.stop)
    verify()
    # Exclusive, fsynced claim. Even two identical waiting controllers cannot spend twice.
    write(root / "midpoint.json", dict(utc=utc(), original_hashes=expected_hashes,
          unused=len(budget.unused), already_reserved=plan["limit_micro_cny"] - budget.left))
    return _finish(root, plan["cells"], budget, clock, send, plan["limit_micro_cny"], prefixes)


def git_blob(source):
    from hashlib import sha1
    content = source.encode()
    return sha1(f"blob {len(content)}\0".encode() + content, usedforsecurity=False).hexdigest()
