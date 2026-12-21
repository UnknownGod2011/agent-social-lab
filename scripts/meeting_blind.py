"""Local assessment packet. Keep the mapping outside the blinded reviewer directory."""
from hashlib import sha256
import json
from pathlib import Path
import secrets
import shutil

from scripts.meeting_run import replay, write
from engine.webstudy import encode

ARTIFACTS = ("grade.json", "build.png", "change.png", "build-mobile.png", "change-mobile.png")


def fingerprint(folder):
    return {p.relative_to(folder).as_posix(): sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob("*")) if p.is_file()}


def controller_hashes(root, slots):
    files = [root.parent / "private-keymap.json", root / "plan.json", root / "outcome.json"]
    files += [root / slot / name for slot in slots for name in ("events.jsonl", "trace.json")]
    return {p.relative_to(root.parent).as_posix(): sha256(p.read_bytes()).hexdigest() for p in files}


def prepare(root: Path):
    slots = replay(root)
    secrets.SystemRandom().shuffle(slots)
    base = root.parent
    target = base / "assessment"
    target.mkdir(mode=0o700)
    mapping = {secrets.token_hex(8): slot for slot in slots}
    write(base / "private-keymap.json", mapping)
    write(base / "controller-seal.json", controller_hashes(root, slots))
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


def verify_grade(row, phase, files):
    if row.get("outage"):
        if row.get("score") is not None:
            raise ValueError("Outage with a score")
        return
    pairs = [[name, files[name]] for name in ("index.html", "app.js", "rules.js", "style.css")]
    data = json.dumps(pairs, ensure_ascii=False, separators=(",", ":")).encode("utf8")
    if row.get("digest") != sha256(data).hexdigest():
        raise ValueError("Wrong build graded")
    expected = {"original": {"reservation", "cancellation", "capacity"}}
    if phase == "change":
        expected["added"] = {"queue", "promotion", "refresh", "duplicates", "empty"}
    for group, names in expected.items():
        checks = row["results"][group]
        if set(checks) != names or not all(type(c["passed"]) is bool for c in checks.values()):
            raise ValueError("Incomplete workflow")
    score = None
    if phase == "change":
        score = 20 * sum(c["passed"] for c in row["results"]["added"].values())
    if row["score"] != score:
        raise ValueError("Workflow and score disagree")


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
        for line in (target / code / "events.jsonl").read_bytes().splitlines():
            packet = json.loads(line)
            verify_grade(grade[packet["phase"]], packet["phase"], packet["files"])
    write(base / "assessment-lock.json", complete)


def assignments(root: Path):
    base = root.parent
    target = base / "assessment"
    if json.loads((base / "assessment-lock.json").read_bytes()) != fingerprint(target):
        raise ValueError("Assessment changed after lock")
    slots = replay(root)
    if json.loads((base / "controller-seal.json").read_bytes()) != controller_hashes(root, slots):
        raise ValueError("Original records or mapping changed")
    mapping = json.loads((base / "private-keymap.json").read_bytes())
    if set(mapping.values()) != set(slots):
        raise ValueError("Slot mismatch")
    for code, slot in mapping.items():
        rows = (root / slot / "events.jsonl").read_bytes().splitlines()
        snapshots = [row["files"] for row in map(json.loads, rows) if row["kind"] == "snapshot"]
        inputs = (target / code / "events.jsonl").read_bytes().splitlines()
        if [row["files"] for row in map(json.loads, inputs)] != snapshots:
            raise ValueError("Snapshot mismatch")
    return mapping


def reveal(root: Path):
    target = root.parent / "assessment"
    mapping = assignments(root)
    for code, slot in mapping.items():
        for name in ARTIFACTS:
            src = target / code / name
            if src.is_file():
                with src.open("rb") as before, (root / slot / name).open("xb") as after:
                    shutil.copyfileobj(before, after)


def verify_copies(root: Path):
    """A copy in a team directory is never independent evidence on its own."""
    root = root.resolve(strict=True)
    for code, slot in assignments(root).items():
        for name in ARTIFACTS:
            sealed = root.parent / "assessment" / code / name
            local = root / slot / name
            if (local.resolve() != local or sealed.is_file() != local.is_file()
                    or (sealed.is_file() and sealed.read_bytes() != local.read_bytes())):
                raise ValueError(f"Assessment copy mismatch for {slot}/{name}")


def check_export(root: Path, plan: dict):
    if plan["kind"] != "exploratory-live":
        return
    if (root / "outcome.json").exists() or any(
            p.name in ARTIFACTS for p in root.glob("w??-??/*")):
        if not (root.parent / "assessment-lock.json").is_file():
            raise ValueError("Live assessment must be locked before export")
        verify_copies(root)
