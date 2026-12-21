"""Local, script-free workshop replay. Run with a private session directory."""

import argparse
import base64
from collections import Counter
import hashlib
from html import escape
import json
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine.webstudy import DEPARTMENTS, ROLES, parse
from scripts.meeting_blind import check_export


CSS = """
:root{color-scheme:light;--ink:#182b32;--muted:#50636a;--line:#d3dddc}
*{box-sizing:border-box}body{margin:auto;padding:clamp(16px,4vw,56px);max-width:1300px;
font:16px/1.5 system-ui,sans-serif;color:var(--ink);background:#f3f6f5;overflow-wrap:anywhere}
h1,h2,h3,p{margin:.5em 0}h1{font-size:clamp(29px,4vw,45px);letter-spacing:-.045em}
h2{letter-spacing:-.025em}small,time,p{color:var(--muted)}a,summary{color:#126659}
summary{cursor:pointer;font-weight:600}summary:hover,a:hover{text-decoration:underline}
section,article{background:white;border:1px solid var(--line);border-radius:16px;
padding:clamp(14px,2vw,26px);min-width:0}section,.grid{margin:24px 0}
.grid,.pair{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(min(236px,100%),1fr))}
.pair{grid-template-columns:repeat(auto-fit,minmax(min(365px,100%),1fr))}
details,li{border-top:1px solid var(--line);padding:12px 0}ol{padding:0;list-style:none}
strong{display:block;font-size:1.15em}progress{width:100%;accent-color:#147d68;height:12px}
code,.msg{display:block;white-space:pre-wrap;tab-size:2;unicode-bidi:plaintext}
code{background:#142933;color:#edf6f2;padding:14px;border-radius:8px;font-size:13px;
max-height:480px;overflow:auto}.msg{background:#e8f5f0;border-radius:2px 14px 14px;padding:12px;margin:8px 0}
img{max-width:100%;max-height:550px;object-fit:contain}.warn{color:#98361c}
.run{display:flex;gap:12px;align-items:baseline;flex-wrap:wrap}
.run h1{margin-right:auto}.grid article>strong{margin-top:10px}
.track{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.track small{grid-column:span 4}.slots{display:grid;grid-template-columns:repeat(4,1fr);gap:4px}
.cell{padding:6px 0;text-align:center;font-size:12px;border-radius:5px;background:#edf0f0;color:#627073}
.edit{background:#11665b;color:white}.note{background:#c8e9e1;color:#10483e}
.invalid{background:#ffe4d4;color:#923717}.key{display:flex;flex-wrap:wrap;gap:6px}
.key span{padding:6px 10px}time{font-size:.85rem}progress{height:10px}
.label{font-size:12px;letter-spacing:.12em;text-transform:uppercase;font-weight:700}
"""


def h(value):
    return escape(str(value if value is not None else "—")).replace("\r", "&#13;")


def guard(data):
    if re.search(r"\b(?:sk-[A-Za-z0-9_-]{28,}|AQ\.[\w-]{40,}|AIza[\w-]{32,})", data):
        raise ValueError("Potential credential detected. Withholding export.")


def artifact(folder, name):
    path = folder / name
    if path.resolve() != path:
        raise ValueError("Linked session artifact refused")
    return path


def read_team(root, cell):
    slot = cell["slot"]
    if not re.fullmatch(r"w[0-9]{2}-[0-9]{2}", slot):
        raise ValueError("Invalid slot")
    folder = artifact(root, slot)
    journal = artifact(folder, "events.jsonl")
    events, warnings, grade = [], [], {}
    if journal.is_file():
        for line, raw in enumerate(journal.read_bytes().splitlines(), 1):
            try:
                event = json.loads(raw)
                if not isinstance(event, dict) or not isinstance(event.get("kind"), str):
                    raise ValueError
                events.append(event)
            except (ValueError, RecursionError):
                warnings.append(f"Unreadable journal line {line}. Totals are partial.")
    if not events:
        warnings.append("No journal records available.")
    grades = artifact(folder, "grade.json")
    if grades.is_file():
        try:
            grade = json.loads(grades.read_bytes())
            if not isinstance(grade, dict):
                raise ValueError
        except (ValueError, RecursionError):
            grade = {}
            warnings.append("Unreadable grade file.")
    return folder, events, warnings, grade


def money(micro):
    return "—" if micro is None else f"¥{micro / 1_000_000:,.6f}"


def total(rows, field):
    values = [r.get(field) for r in rows]
    if values and all(type(n) is int and n >= 0 for n in values):
        return sum(values)


def stats(events, live):
    holds = [r for r in events if r["kind"] == "reservation"]
    replies = [r for r in events if r["kind"] == "response"]
    counts = [r["usage"] for r in replies if isinstance(r.get("usage"), dict)]
    cost = tokens = None
    if live and counts and len(counts) == len(replies) and all(r.get("model") == "deepseek-flash" for r in replies):
        hits, misses, output = (total(counts, k) for k in (
            "prompt_cache_hit_tokens", "prompt_cache_miss_tokens", "completion_tokens"))
        if None not in (hits, misses, output):
            # DeepSeek Flash peak CNY per million tokens. Off-peak charges may be lower.
            cost = hits * .04 + misses * 2 + output * 8
            tokens = hits + misses + output
    return dict(attempts=len(holds) or None, replies=len(replies) or None,
                reserved=total(holds, "reserved_micro_cny"), ms=total(replies, "elapsed_ms"),
                tokens=tokens, cost=cost)


def summary(s):
    duration = "—" if s["ms"] is None else f'{s["ms"] / 1000:,.2f} s'
    return (f'{h(s["attempts"])} reserved attempts · {h(s["replies"])} replies · {duration} summed latency'
            f'<br>{h(s["tokens"])} tokens · {money(s["cost"])} estimated · {money(s["reserved"])} reserved')


def bar(label, count, maximum):
    meter = f'<progress aria-label="{label}" value="{count}" max="{maximum}"></progress>' if maximum else ""
    return f'<strong>{label} · {count}/{maximum}</strong>{meter}' if maximum else f'<p>{label} · unavailable</p>'


def checks(grade, phase, group):
    row = grade.get(phase) or {}
    if row.get("outage"):
        return {}
    return (row.get("results") or {}).get(group) or {}


def turn_chart(work):
    """Two fixed rounds per phase. A rejected submission is distinct from no turn."""
    body = '<div class="track">'
    for phase, label in (("build", "Initial"), ("change", "Waitlist")):
        body += f'<div class="slots"><small>{label}</small>'
        rows = [row for row in work if row["phase"] == phase]
        for index in range(8):
            if index >= len(rows):
                body += '<span class="cell" title="Unrecorded">·</span>'
                continue
            row = rows[index]
            reply = parse(row.get("raw"), phase) if row.get("valid") else None
            kind = "invalid" if not reply else "edit" if reply["source"] is not None else "note"
            role = {"design": "UI", "frontend": "App", "backend": "Data", "qa": "QA"}.get(row.get("role"), "?")
            body += f'<span class="cell {kind}" title="{role} · round {index//4 + 1} · {kind}">{role}</span>'
        body += "</div>"
    return body + "</div>"


def rejection(row):
    """Descriptive audit only, never feed the rejected submission back to the engine."""
    try:
        obj = json.loads(row.get("raw", ""))
    except (ValueError, TypeError, RecursionError):
        return "Incomplete or malformed JSON"
    if not isinstance(obj, dict):
        return "Expected an object"
    reasons = []
    if row.get("phase") != "prepare" and set(obj) != {"text", "source", "to"}:
        reasons.append("Extra type field" if "type" in obj else "Unexpected or missing field")
    if isinstance(obj.get("text"), str) and len(obj["text"]) > 480:
        reasons.append("Note exceeds 480 characters")
    reason = " · ".join(reasons) or "Schema, source or finish check failed"
    source = obj.get("source")
    if isinstance(source, str) and source and row.get("phase") != "prepare":
        reason += f'<details><summary>Rejected source · never applied</summary><code>{h(source)}</code></details>'
    return reason


def card(dept, events, grade, live):
    content = f'<article><h2><a href="#{dept}">{dept} · {h(DEPARTMENTS[dept]["name"])}</a></h2>'
    work = [e for e in events if e["kind"] == "turn" and e.get("phase") in ("build", "change")]
    content += bar("Work turns", len(work), 16 if work else None)
    content += turn_chart(work)
    if work:
        valid = sum(row.get("valid") is True for row in work)
        content += f'<p>{valid} valid · {len(work)-valid} invalid or interrupted</p>'
    for label, phase, group in (("Initial", "build", "original"), ("Retested", "change", "original"),
                                ("Waitlist", "change", "added")):
        rows = checks(grade, phase, group)
        outcomes = [v.get("passed") for v in rows.values()]
        if any(type(v) is not bool for v in outcomes):
            outcomes = []
        content += bar(label, sum(outcomes), len(outcomes))
    content += f'<p>{summary(stats(events, live))}</p>'
    calls = []
    for event in events:
        if event["kind"] == "reservation":
            amount = event.get("reserved_micro_cny")
            note = f'Reserved {money(amount if type(amount) is int else None)} · {h(event.get("key"))}'
        elif event["kind"] == "response":
            measured = stats([event], live)
            note = (f'{h(event.get("model"))} · {h(event.get("finish_reason"))} · '
                    f'{h(measured["ms"])} ms · {h(measured["tokens"])} tokens · {money(measured["cost"])} estimated')
        else:
            continue
        calls.append(f'<li><time>{h(event.get("utc"))}</time><br>{note}</li>')
    if calls:
        content += f'<details><summary>Request history</summary><ol>{"".join(calls)}</ol></details>'
    return content + "</article>"


def review(folder, phase, grade):
    row = grade.get(phase) or {}
    body = f'<div><h3>{phase.title()} checks</h3>'
    if row.get("outage"):
        return body + '<p class="warn">Evaluation interrupted · checks unavailable</p></div>'
    if not row.get("results"):
        body += "<p>Checks unavailable</p>"
    for group, results in (row.get("results") or {}).items():
        body += f'<b>{h(group)}</b>'
        for name, outcome in results.items():
            passed = outcome.get("passed")
            state = "Pass" if passed is True else "Fail" if passed is False else "Unavailable"
            body += f'<p>{state} · {h(name)} {h(outcome.get("cause", ""))}</p>'
    image = artifact(folder, phase + ".png")
    if image.is_file() and image.stat().st_size <= 8_000_000:
        data = image.read_bytes()
        if data.startswith(b"\x89PNG\r\n\x1a\n"):
            encoded = base64.b64encode(data).decode("ascii")
            return body + f'<img alt="{phase} capture" src="data:image/png;base64,{encoded}"></div>'
    return body + "<p>Screenshot unavailable</p></div>"


def timeline(events, dept):
    messages, edits = Counter(), Counter()
    lines = []
    for e in events:
        kind = e["kind"]
        when = f'<time>{h(e.get("utc"))}</time>'
        if kind == "turn":
            role, phase = e.get("role"), e.get("phase")
            reply = parse(e.get("raw"), phase, allow_pass=dept == "B") if e.get("valid") is True else None
            item = f'<b>{h(role)}</b> · {h(phase)} · round {h(e.get("round"))}'
            if e.get("interruption"):
                item += " · Interrupted"
            elif not reply or role not in ROLES:
                item += ' · <span class="warn">Invalid turn · unpublished</span>'
                item += '<br>' + rejection(e)
            elif reply.get("pass"):
                item += " · Private pass · unpublished"
            else:
                messages[role] += 1
                item += f' → {h(reply.get("to") or "team")}<div class="msg">{h(reply["text"])}</div>'
                if reply.get("source") is not None:
                    edits[role] += 1
                    item += f'<details><summary>Submitted source</summary><code>{h(reply["source"])}</code></details>'
            item += f'<small> · cap {h(e.get("cap"))} · prompt {h(e.get("prompt_sha256"))}</small>'
        elif kind == "snapshot":
            item = f'<details><summary>{h(e.get("phase"))} snapshot · {h(e.get("commit"))}</summary>'
            for name, source in (e.get("files") or {}).items():
                item += f'<details><summary>{h(name)}</summary><code>{h(source)}</code></details>'
            item += "</details>"
        elif kind == "failure":
            item = f'<span class="warn">Failure · {h(e.get("code"))}</span>'
        elif kind == "response" and e.get("finish_reason") != "stop":
            item = f'<span class="warn">Completion ended · {h(e.get("finish_reason"))}</span>'
        else:
            continue
        lines.append(f'<li>{when}<br>{item}</li>')
    if not lines:
        return "<p>No recorded turns or checkpoints yet.</p>"
    roles = "".join(f'<p><b>{role}</b><br>Messages {messages[role]} · Edits {edits[role]}</p>'
                    for role in ROLES if role in messages)
    return f'<div class="grid">{roles}</div><details><summary>Conversation &amp; checkpoints</summary><ol>{"".join(lines)}</ol></details>'


def generate(root: Path) -> Path:
    root = Path(root).resolve(strict=True)
    plan = json.loads(artifact(root, "plan.json").read_bytes())
    check_export(root, plan)
    live = plan["kind"] == "exploratory-live"
    label = "Exploratory live session" if live else "Offline preflight · no research results"
    if live and not (root / "outcome.json").exists():
        label += " · Incomplete history · unverified"
    cards, details, combined = [], [], []
    for cell in sorted(plan["cells"], key=lambda c: c["department"]):
        dept = cell["department"]
        folder, events, warnings, grade = read_team(root, cell)
        combined.extend(events)
        cards.append(card(dept, events, grade, live))
        notice = "".join(f'<p class="warn">{h(w)}</p>' for w in warnings)
        reviews = "".join(review(folder, phase, grade) for phase in ("build", "change"))
        details.append(f'<section id="{dept}"><a href="#top">↑ Comparison</a><h2>{dept} · '
                       f'{h(DEPARTMENTS[dept]["name"])} · {h(cell["slot"])}</h2>{notice}'
                       f'<div class="pair">{reviews}</div>{timeline(events, dept)}</section>')
    style_hash = base64.b64encode(hashlib.sha256(CSS.encode()).digest()).decode("ascii")
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; base-uri 'none'; form-action 'none'; style-src 'sha256-{style_hash}'; img-src data:">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Private workshop review</title><style>{CSS}</style></head><body id="top">
<div class="label">Private · Beyond Task Talk · {label}</div>
<div class="run"><h1>Workshop booking</h1><strong>Split requirements · A–D</strong></div>
<p>One seat, four independent teams. Each developer receives one part of a waitlist request at minute 60.
The second half closes at minute 120 or after the remaining eight opportunities are consumed.</p>
<p>{h(plan.get("model"))} · Planned coding start {h(plan.get("start_utc"))} · CNY ceiling {money(plan.get("limit_micro_cny"))}</p>
<strong>{summary(stats(combined, live))}</strong>
<p>Only recorded replies contribute to estimated costs. Peak CNY per million tokens
is 2 for new input, 0.04 for cached input and 8 for output. Reservations are separate.
Actual billing may differ. A dash means unavailable.</p>
<div class="key"><span class="cell edit">File submitted</span><span class="cell note">Note only</span>
<span class="cell invalid">Rejected or interrupted</span><span class="cell">Unrecorded</span></div>
<div class="grid">{"".join(cards)}</div>
<p>Work turns include invalid submissions and exclude preparation. Check bars show passed checks among recorded checks.
Retested covers the original features after the waitlist request.
Edits count accepted file submissions. This single workshop cannot establish a treatment effect.</p>
{"".join(details)}</body></html>"""
    guard(html)
    target = artifact(root, "report.html")
    with NamedTemporaryFile(dir=root, delete=False) as tmp:
        tmp.write(html.encode("utf-8", "backslashreplace"))
    Path(tmp.name).replace(target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    generate(parser.parse_args().root)
