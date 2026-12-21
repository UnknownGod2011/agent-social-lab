"""Build descriptive metrics only after the external assessment has been locked."""
from collections import Counter
import csv
from datetime import datetime
import json
from pathlib import Path
from statistics import median

from engine.webstudy import ROLES
from scripts.meeting_audit import audit
from scripts.meeting_blind import assignments
from scripts.meeting_report import guard, stats


def seconds(end, start):
    return round((datetime.fromisoformat(end)-datetime.fromisoformat(start)).total_seconds(), 3)


def measure(rows, department, grade):
    report = audit(rows, department)
    screen = report["screens"]
    msgs = report["messages"]
    requests = [e for e in rows if e["kind"] == "reservation"]
    turns = [e for e in rows if e["kind"] == "turn"]
    replies = [e for e in rows if e["kind"] == "response"]
    if not (len(requests) == len(replies) == len(turns)):
        raise ValueError("Unmatched request or response")
    tags = []
    for i, msg in enumerate(msgs):
        msg["screen"] = screen[i]
    for req, resp, event in zip(requests, replies, turns):
        if event["valid"]:
            tags.append("accepted")
        elif resp["finish_reason"] != "stop":
            tags.append(resp["finish_reason"])
        else:
            try:
                data = json.loads(resp["raw"])
            except ValueError:
                tags.append("malformed JSON")
                continue
            if not isinstance(data, dict):
                tags.append("other schema")
            elif "type" in data:
                tags.append("extra type field")
            elif isinstance(data.get("text"), str) and len(data["text"]) > 480:
                tags.append("long text")
            else:
                tags.append("other schema or source")
    phases = {}
    for phase in ("prepare", "build", "change"):
        group = [e for e in turns if e["phase"] == phase]
        messages = [m for m in msgs if m["phase"] == phase]
        indices = [i for i, turn in enumerate(turns) if turn["phase"] == phase]
        costs = stats([e for i in indices for e in (requests[i], replies[i])], True)
        if not indices:
            phases[phase] = None
            continue
        start = requests[indices[0]]["utc"]
        last = replies[indices[-1]]["utc"]
        snap = next((e for e in rows if e["kind"] == "snapshot" and e["phase"] == phase), None)
        phases[phase] = dict(calls=len(indices), start=start, last=last, elapsed_s=seconds(last,start),
            sealed=snap["utc"] if snap else None, latency_ms=costs["ms"], tokens=costs["tokens"],
            cny=costs["cost"]/1e6, valid=sum(e["valid"] for e in group), messages=len(messages),
            addressed=sum(bool(m["to"]) for m in messages), edits=sum(m["submitted"] for m in messages),
            changes=sum(m["changed"] for m in messages), validation=dict(Counter(tags[i] for i in indices)))
    waiting = seconds(phases["change"]["start"], phases["build"]["sealed"])
    costs = stats(rows, True)
    usage = {k:sum(r["usage"][k] for r in replies)
             for k in ("prompt_cache_hit_tokens", "prompt_cache_miss_tokens", "completion_tokens")}
    report.update(phases=phases, waiting_s=waiting, metering=costs, usage=usage,
                  median_ms=median(r["elapsed_ms"] for r in replies), grades=grade)
    return report


def analyze(root):
    base = root.parent
    packets = {slot: base / "assessment" / code for code, slot in assignments(root).items()}
    plan = json.loads((root / "plan.json").read_bytes())
    if plan["kind"] != "exploratory-live":
        raise ValueError("Live plans only")
    result = {}
    for cell in sorted(plan["cells"], key=lambda c: c["department"]):
        folder = root / cell["slot"]
        rows = [json.loads(x) for x in (folder / "events.jsonl").read_bytes().splitlines()]
        original = packets[cell["slot"]] / "grade.json"
        if original.read_bytes() != (folder / "grade.json").read_bytes():
            raise ValueError("Assessment copy mismatch")
        grade = json.loads(original.read_bytes())
        result[cell["department"]] = measure(rows, cell["department"], grade)
    return result


def export(root, result):
    data = json.dumps(result, indent=2, ensure_ascii=False)
    guard(data)
    (root / "observations.json").write_text(data, encoding="utf8")
    with (root / "measures.csv").open("w", encoding="utf8", newline="") as stream:
        fields = ["team","stage","role","opportunities","accepted_messages","directed",
                  "source_submissions","changed_source","questions","suggestion_flags","exact_repeats","near_repeats"]
        table = csv.writer(stream)
        table.writerow(fields)
        for dep, report in result.items():
            for p in report["phases"]:
                if not report["phases"][p]:
                    continue
                for role in ROLES:
                    messages = [m for m in report["messages"] if m["phase"]==p and m["role"]==role]
                    flags = Counter(flag for m in messages for flag in m["screen"]["flags"])
                    table.writerow([dep,p,role,2,len(messages),sum(bool(m["to"]) for m in messages),
                        sum(m["submitted"] for m in messages),sum(m["changed"] for m in messages),
                        sum(m["screen"]["question"] for m in messages),
                        sum(m["screen"]["suggestion"] for m in messages),
                        flags["exact repeat"],flags["near repeat"]])


if __name__ == "__main__":
    import sys
    root = Path(sys.argv[1])
    export(root, analyze(root))
