"""Local assessment packet. Keep the mapping outside the blinded reviewer directory."""
from hashlib import sha256
import json
from pathlib import Path
import secrets
import shutil

from scripts.meeting_run import replay, write
from engine.webstudy import encode


def fingerprint(folder):
    return {p.relative_to(folder).as_posix(): sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob("*")) if p.is_file()}


def prepare(root: Path):
    slots = replay(root)
    secrets.SystemRandom().shuffle(slots)
    base = root.parent
    target = base / "assessment"
    target.mkdir(mode=0o700)
    mapping = {secrets.token_hex(8): slot for slot in slots}
    write(base / "private-keymap.json", mapping)
    for code in sorted(mapping):
        folder = target / code
        folder.mkdir()
        records = (root / mapping[code] / "events.jsonl").read_bytes()
        rows = [json.loads(line) for line in records.splitlines()]
        with (folder / "events.jsonl").open("x", encoding="utf8", newline="\n") as out:
            for row in rows:
                if row["kind"] != "snapshot":
                    continue
                phase = row["phase"]
                out.write(encode(dict(kind="snapshot", phase=phase, files=row["files"])) + "\n")
                for name, source in row["files"].items():
                    (folder / f"{phase}-{name}.txt").write_bytes(source.encode())
    write(base / "sealed.json", fingerprint(target))
    return target


def lock(root: Path):
    """Seal findings before revealing which assignment produced which packet."""
    base = root.parent
    target = base / "assessment"
    prior = json.loads((base / "sealed.json").read_bytes())
    complete = fingerprint(target)
    if not all(complete.get(p) == h for p, h in prior.items()):
        raise ValueError("Blinded input changed")
    if not (target / "review.md").stat().st_size:
        raise ValueError("Reviewer record missing")
    for code in {f.split("/")[0] for f in prior}:
        grade = json.loads((target / code / "grade.json").read_bytes())
        for phase in ("build", "change"):
            row = grade[phase]
            if not (row.get("outage") or row.get("results")):
                raise ValueError("Missing measurement status")
    write(base / "assessment-lock.json", complete)


def reveal(root: Path):
    base = root.parent
    target = base / "assessment"
    if json.loads((base / "assessment-lock.json").read_bytes()) != fingerprint(target):
        raise ValueError("Assessment changed after lock")
    mapping = json.loads((base / "private-keymap.json").read_bytes())
    if set(mapping.values()) != set(replay(root)):
        raise ValueError("Slot mismatch")
    for code, slot in mapping.items():
        rows = (root / slot / "events.jsonl").read_bytes().splitlines()
        snapshots = [row["files"] for row in map(json.loads, rows) if row["kind"] == "snapshot"]
        inputs = (target / code / "events.jsonl").read_bytes().splitlines()
        if [row["files"] for row in map(json.loads, inputs)] != snapshots:
            raise ValueError("Snapshot mismatch")
    for code, slot in mapping.items():
        for name in ("grade.json", "build.png", "change.png", "build-mobile.png", "change-mobile.png"):
            src = target / code / name
            if src.is_file():
                with src.open("rb") as before, (root / slot / name).open("xb") as after:
                    shutil.copyfileobj(before, after)
