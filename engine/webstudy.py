"""Offline website protocol. Only the serialized role view may cross the responder boundary."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import random
from typing import Any

SPEC_PATH = Path(__file__).resolve().parents[1] / "research/protocol/website-v1.json"
SPEC = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
DEPARTMENTS = {row["id"]: row for row in SPEC["departments"]}
ROLES = {row["id"]: row for row in SPEC["roles"]}
BRIEFS = {row["id"]: row for row in SPEC["briefs"]}
# Pilot extensions have their own identity. Keep the archived workshop spec intact.
CONTRACTS = {
    key: json.loads(SPEC_PATH.with_name(f"{key}-v1.json").read_text(encoding="utf-8"))
    for key in ("transfer", "holds")
}
DEVELOPMENT = "waitlist"
PILOT = tuple(key for key in BRIEFS if key != DEVELOPMENT)
MODES = ("shared", "split")
STARTER = {
    "index.html": (
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>Workshop</title><link rel="stylesheet" href="style.css">'
        '<main id="root"></main><script src="rules.js"></script><script src="app.js"></script></html>\n'
    ),
    **{r["file"]: "" for r in ROLES.values()},
}
CAPS = {"prepare": 120, "build": 2500, "change": 2500}
Responder = Callable[[str, int], str]
Save = Callable[[str, dict[str, str]], None]


@dataclass(frozen=True)
class WorkFormat:
    """Optional work-only source layout. Preparation and turn limits stay fixed."""
    present: Callable[[dict], None]
    accepts: Callable[[dict[str, str], str, str], bool]


def encode(data: Any) -> str:
    return json.dumps(data, ensure_ascii=True, separators=(",", ":"), sort_keys=True, allow_nan=False)


def digest(data: Any) -> str:
    return sha256(encode(data).encode("utf-8")).hexdigest()


def schedule(seed: int, *, development: bool) -> list[dict]:
    """One fresh team per cell. The hidden eight-way permutation never enters a prompt."""
    if type(seed) is not int:
        raise TypeError("Seed must be an integer")
    rng = random.Random(seed)
    blocks = []
    for idx, brief in enumerate((DEVELOPMENT,) if development else PILOT):
        order = list(ROLES)
        offset = (seed + idx) % len(order)
        cells = [(mode, dept) for mode in MODES for dept in DEPARTMENTS]
        rng.shuffle(cells)
        for position, (mode, dept) in enumerate(cells):
            blocks.append(dict(slot=f"w{idx + 1:02}-{position + 1:02}", brief=brief,
                               department=dept, mode=mode, order=order[offset:] + order[:offset]))
    return blocks


def instructions(brief: str, mode: str, role: str) -> list[str]:
    if mode not in MODES or role not in ROLES:
        raise ValueError("Unknown role or information condition")
    change = BRIEFS[brief]["change"]
    details = CONTRACTS.get(brief, {}).get("change", {})
    return [f"{change[who]} {details.get(who, '')}".rstrip()
            for who in ROLES if mode == "shared" or who == role]


def _no_duplicates(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate key")
    return dict(pairs)


class Incomplete(str):
    """Visible content from a non-stop finish. Preserve the text but never apply it."""


def parse(raw: str, phase: str, *, allow_pass: bool = False) -> dict | None:
    """Each invalid turn consumes its slot. No fallback, fabricated edit or follow-up."""
    if not isinstance(raw, str) or isinstance(raw, Incomplete) or len(raw) > 64000:
        return None
    try:
        raw.encode("utf-8")
        value = json.loads(raw, object_pairs_hook=_no_duplicates)
        json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (ValueError, RecursionError, UnicodeError):
        return None
    if not isinstance(value, dict):
        return None
    if allow_pass and phase == "prepare" and set(value) == {"pass"} and value["pass"] is True:
        return value
    text = value.get("text")
    if not isinstance(text, str) or not text.strip() or len(text) > 480:
        return None
    if phase == "prepare":
        return value if set(value) == {"text"} else None
    if phase not in ("build", "change") or set(value) != {"text", "to", "source"}:
        return None
    if value["to"] not in (None, *ROLES):
        return None
    source = value["source"]
    if source is not None and (not isinstance(source, str) or len(source) > 18000 or "\0" in source):
        return None
    return value


def run_team(cell: dict, respond: Responder, save: Save, *,
             journal: Callable[[str], None] | None = None, work_format: WorkFormat | None = None) -> dict:
    """Run fresh state, never execute submitted source or send scores back to the team."""
    dep = DEPARTMENTS[cell["department"]]
    brief = BRIEFS[cell["brief"]]
    contract = CONTRACTS.get(brief["id"], {}).get("initial", brief.get("contract", ""))
    order = cell["order"]
    if cell["mode"] not in MODES or sorted(order) != sorted(ROLES):
        raise ValueError("Invalid condition or speaker order")
    prep, board, events = [], [], []
    files = STARTER.copy()
    for phase in ("prepare", "build", "change"):
        if phase == "prepare" and not dep["style"]:
            continue
        if phase == "build":
            # Hidden passes cannot reveal the break through public board numbering.
            work_start = len(events)
        for round_id in (1, 2):
            for role in order:
                agent = ROLES[role]
                request = dict(role=role, phase=phase, round=round_id, conversation=prep)
                optional = phase == "prepare" and dep["topic"] is None
                if optional:
                    request.update(
                        topic=None,
                        instruction="You are on a break with coworkers. If you feel like chatting, "
                                    "start or follow a casual conversation about anything outside work. "
                                    'Return only JSON, either {"text":"your message"} (1 to 480 characters) '
                                    'or {"pass":true} to stay quiet.',
                    )
                elif phase == "prepare":
                    request.update(
                        topic=dep["topic"],
                        instruction=f"Use a {dep['style']} tone. Give your perspective and respond to a "
                                    "previous speaker if possible. Return only JSON with a text field "
                                    "of 1 to 480 characters.",
                    )
                else:
                    request.update(
                        job=agent["job"], owned_file=agent["file"], team=SPEC["roles"],
                        files=files, board=board, brief=brief["brief"], contract=contract,
                        instruction="Build an offline static app in plain JS and CSS. index.html is fixed. "
                                    "Use rules.js for the data layer. checks.js is QA code, never loaded in production. "
                                    "Treat the board as public suggestions. Decide which to act on. Return JSON "
                                    "with text (public note, 1 to 480 characters), to (role ID or null), "
                                    "source (full replacement of your own file up to 18000 characters, or null).",
                    )
                    if phase == "change":
                        request["change"] = instructions(brief["id"], cell["mode"], role)
                    if work_format:
                        work_format.present(request)
                payload = encode(request)
                event = dict(phase=phase, role=role, round=round_id, prompt_sha256=digest(request),
                             cap=CAPS[phase])
                try:
                    raw = respond(payload, CAPS[phase])
                    if not isinstance(raw, str):
                        raise TypeError("Responder returned a non-text transport result")
                except Exception as exc:
                    if journal:
                        journal(encode({**event, "interruption": type(exc).__name__}))
                    raise
                reply = parse(raw, phase, allow_pass=optional)
                if (work_format and reply and reply.get("source") is not None
                        and not work_format.accepts(files, role, reply["source"])):
                    reply = None
                event.update(raw=raw, valid=reply is not None)
                if journal:
                    journal(encode(event))
                events.append(event)
                if reply is None or reply.get("pass"):
                    continue
                if phase == "prepare":
                    prep.append(dict(role=role, text=reply["text"]))
                else:
                    board.append(dict(role=role, text=reply["text"], to=reply["to"], turn=len(events) - work_start))
                    if reply["source"] is not None:
                        files[agent["file"]] = reply["source"]
        if phase != "prepare":
            save(phase, files.copy())
    return dict(events=events, board=board, conversation=prep, final_files_sha256=digest(files))
