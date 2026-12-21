"""Build the private offline player. Only visible fields reach the page, never runnable sites."""
import argparse
import base64
from difflib import unified_diff
import hashlib
from html import escape
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine.meeting import TEAM, SEPARATOR
from engine.webstudy import BRIEFS, DEPARTMENTS, STARTER, digest, parse
from scripts.meeting_blind import check_export
from scripts.meeting_report import artifact, guard, read_team, stats

ASSETS = ROOT / "scripts/replay"
FONTS = ROOT / "web/public/assets/fonts"
TITLES = {"design": "UI engineer", "frontend": "Application engineer",
          "backend": "Booking engineer", "qa": "QA & integration engineer"}
ROLES = {r["id"]: dict(name=TITLES[r["id"]], job=r["job"], file=r["file"]) for r in TEAM}
STAGES = ("build", "change")


def _diff(name, old, new):
    lines = unified_diff(old.splitlines(True), new.splitlines(True),
                         fromfile="before/" + name, tofile="after/" + name)
    return "".join(line if line.endswith("\n") else line + "\n\\ No newline at end of file\n" for line in lines)


def _invalid(raw, phase, finish):
    """A rejected submission may be inspected, but never presented as a delivered message."""
    if finish and finish != "stop":
        return {"reason": "Output stopped · " + finish}
    try:
        obj = json.loads(raw)
        if not isinstance(obj, dict):
            raise ValueError
    except (TypeError, ValueError, RecursionError):
        return {"reason": "Malformed or empty response"}
    reasons = []
    if "type" in obj:
        reasons.append("Unexpected type field")
    if isinstance(obj.get("text"), str) and len(obj["text"]) > 480:
        reasons.append("Message exceeds 480 characters")
    audit = {"reason": " · ".join(reasons) or "Response failed validation"}
    if phase in STAGES and isinstance(obj.get("source"), str):
        audit["rejected"] = obj["source"]
    return audit


def transcript(rows, dept, live):
    """Reconstruct per-owner diffs only from accepted sources. Keep original journal order."""
    history = []
    sources = {**STARTER, "view.js": ""}
    response = {}
    started = None
    for row in rows:
        entry = {"utc": row.get("utc"), "phase": row.get("phase")}
        kind = row["kind"]
        if kind == "reservation":
            response = {}
            started = row.get("utc")
        elif kind == "response":
            response = dict(stats([row], live), finish=row.get("finish_reason"), start=started)
        elif kind == "turn":
            phase, role = row["phase"], row["role"]
            if role not in ROLES or phase not in ("prepare", *STAGES):
                raise ValueError("Unknown role or phase")
            entry.update(role=role, round=row["round"], meter=response, type="invalid")
            raw = row.get("raw")
            reply = parse(raw, phase, allow_pass=dept == "B") if row.get("valid") is True else None
            if row.get("interruption"):
                entry.update(type="failure", reason="Interrupted before turn completion")
            elif not reply:
                entry.update(_invalid(raw, phase, response.get("finish")))
            elif reply.get("pass"):
                entry.update(type="pass")
            else:
                entry.update(type="note", text=reply["text"], to=reply.get("to"))
                source = reply.get("source")
                if source is not None:
                    replacements = {ROLES[role]["file"]: source}
                    if role == "design":
                        css, js = source.split(SEPARATOR, 1)
                        replacements = {"style.css": css, "view.js": js}
                    entry.update(type="edit", files=replacements, changes={
                        name: _diff(name, sources[name], value) for name, value in replacements.items()})
                    sources.update(replacements)
            history.append(entry)
            response = {}
            started = None
        elif kind == "snapshot" and row["phase"] in STAGES:
            files = row["files"]
            if set(files) != set(STARTER) or ("sha256" in row and row["sha256"] != digest(files)):
                raise ValueError("Unverified snapshot")
            history.append(dict(entry, type="snapshot", files=files, commit=row["commit"]))
        elif kind == "failure":
            history.append(dict(entry, type="failure", reason=row.get("code", "Controller stopped")))
    return history


def _b64(path):
    return base64.b64encode(path.read_bytes()).decode("ascii")


def _review(folder, stage, result):
    """Images are pixels from the evaluator. Do not pass through diagnostic logs or markup."""
    photos = {}
    for device, suffix in (("desktop", ""), ("mobile", "-mobile")):
        path = artifact(folder, stage + suffix + ".png")
        if path.is_file() and path.stat().st_size <= 8_000_000:
            with path.open("rb") as f:
                if f.read(8) == b"\x89PNG\r\n\x1a\n":
                    photos[device] = _b64(path)
    checks = []
    for group, outcomes in (result.get("results") or {}).items():
        for name, outcome in outcomes.items():
            passed = outcome.get("passed")
            checks.append(dict(group=group, name=name, cause=outcome.get("cause"),
                               passed=passed if type(passed) is bool else None))
    extra = {}
    for label, observation in (result.get("exploratory") or {}).items():
        if label in ("desktop", "mobile", "keyboard", "blankFeedback", "cancelPromoted", "rebook", "upgrade"):
            extra[label] = {k: observation[k] for k in (
                "passed", "cause", "blocked", "width", "height", "overflowPx", "labelMarkup", "fieldInvalid",
                "visibleTextChanged", "buttonDisabled", "bodyTextLength") if k in observation}
            if observation.get("outage"):
                extra[label]["outage"] = True
    return dict(images=photos, checks=checks, interrupted=bool(result.get("outage")),
                extra=extra, extraInterrupted=bool(result.get("exploratory_outage")))


def project(root):
    plan = json.loads(artifact(root, "plan.json").read_bytes())
    check_export(root, plan)
    teams = {}
    live = plan.get("kind") == "exploratory-live"
    all_rows = []
    for cell in sorted(plan["cells"], key=lambda c: c["department"]):
        dept = cell["department"]
        if dept not in DEPARTMENTS or dept in teams:
            raise ValueError("Invalid or repeated department")
        folder, rows, warnings, grade = read_team(root, cell)
        if live and not (root / "outcome.json").exists():
            warnings.append("Incomplete history. The final records have not been verified.")
        all_rows.extend(rows)
        teams[dept] = dict(
            name=DEPARTMENTS[dept]["name"], events=transcript(rows, dept, live),
            totals=stats(rows, live), warnings=warnings,
            reviews={s: _review(folder, s, grade.get(s) or {}) for s in STAGES},
        )
    if not teams:
        raise ValueError("No departments in plan")
    brief = BRIEFS["waitlist"]
    return dict(live=live, teams=teams, roles=ROLES, brief=brief["brief"], changes=brief["change"],
                totals=stats(all_rows, live), start=plan["start_utc"], model=plan["model"],
                ceiling=plan["limit_micro_cny"], seed=plan.get("seed"),
                links=[name for name in ("index", "report", "analysis") if artifact(root, name + ".html").is_file()])


def _hash(text):
    return base64.b64encode(hashlib.sha256(text.encode()).digest()).decode("ascii")


def generate(root: Path) -> Path:
    root = root.resolve(strict=True)
    data = json.dumps(project(root), ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    guard(data)
    script = (ASSETS / "player.js").read_text(encoding="utf8")
    style = (ASSETS / "player.css").read_text(encoding="utf8")
    licenses = []
    for font in ("bricolagegrotesque", "dmsans"):
        style = style.replace("@" + font + "@", _b64(FONTS / (font + ".woff2")))
        licenses.append((FONTS / (font + "-LICENSE.txt")).read_text(encoding="utf8"))
    page = (ASSETS / "index.html").read_text(encoding="utf8")
    page = page.replace("@cssHash@", _hash(style)).replace("@jsHash@", _hash(script))
    page = page.replace("@style@", style).replace("@script@", script)
    page = page.replace("@licenses@", escape("\n".join(licenses)))
    # Last insertion only. An authored message cannot close the inert data element.
    page = page.replace("@record@", data.replace("<", r"\u003c"))
    target = artifact(root, "replay.html")
    with NamedTemporaryFile(dir=root, delete=False) as f:
        f.write(page.encode())
    Path(f.name).replace(target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    print(generate(parser.parse_args().root))
