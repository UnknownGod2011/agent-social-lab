"""Offline screening of observable public messages. Flags are for review, never outcome labels."""
from collections import Counter
from difflib import SequenceMatcher
import json
import re

from engine.meeting import SEPARATOR
from engine.webstudy import ROLES, parse

GENERIC = re.compile(
    r"(?:i agree|agreed|great work|let s continue|i will complete my task|everything looks good|"
    r"good job|ok|okay|thanks|sounds good|yes|got it)(?: team| everyone| thanks)?$")
EDIT = re.compile(r"\b(?:implemented|added|changed|fixed|updated|built|completed|wired|removed|replaced)\b")
REQUEST = re.compile(r"\b(?:please|should|must|suggest|recommend|could you|make sure|need to|try|consider)\b")
NEGATIVE = re.compile(r"\b(?:not|never|don t|won t|no|cannot|can t|avoid)\b")
STOP = set("the this that these those and from have will would should with there they please "
           "when into your could where why how what done you for check review are has not".split())


def normalize(text):
    return " ".join(re.findall(r"\w+", text.casefold()))


def terms(text):
    return {s for s in text.split() if len(s) > 2} - STOP


def public(rows, department):
    files = {role: "" for role in ROLES}
    messages, issues = [], []
    prior = None
    work_turn = 0
    prep, board = [], []
    for row in rows:
        if row["kind"] == "reservation":
            prior = json.loads(row["request"]["messages"][1]["content"])
            if prior["conversation"] != prep:
                issues.append("preparation history")
            if prior["phase"] != "prepare":
                if prior["board"] != board:
                    issues.append("workboard order or content")
                css, _, view = files["design"].partition(SEPARATOR)
                expected = {r["file"]: files[k] for k, r in ROLES.items()}
                expected.update({"style.css": css, "view.js": view})
                if any(prior["files"].get(k) != v for k, v in expected.items()):
                    issues.append("team file state")
            continue
        if row["kind"] != "turn":
            continue
        phase, role = row["phase"], row["role"]
        if prior is None or any(prior.get(k) != row[k] for k in ("phase", "role", "round")):
            issues.append("missing or mismatched request")
        prior = None
        if phase != "prepare":
            work_turn += 1
        if not row.get("valid"):
            continue
        reply = parse(row["raw"], phase, allow_pass=department == "B")
        if not reply:
            raise ValueError("Invalid record marked valid")
        if reply.get("pass"):
            continue
        note = dict(role=role, text=reply["text"])
        if phase == "prepare":
            prep.append(note)
        else:
            board.append(dict(**note, to=reply["to"], turn=work_turn))
        source = reply.get("source")
        changed = source is not None and source != files[role]
        if source is not None:
            files[role] = source
        messages.append(dict(**note, to=reply.get("to"), phase=phase, utc=row["utc"], round=row["round"],
                             changed=changed, submitted=source is not None))
    return messages, issues


def screen(messages):
    """Preserve chronological numbers. Screen within prep or work separately."""
    results = []
    texts = [normalize(m["text"]) for m in messages]
    for i, msg in enumerate(messages):
        t = texts[i]
        work = msg["phase"] != "prepare"
        earlier = [j for j in range(i) if (messages[j]["phase"] != "prepare") == work]
        following = [j for j in range(i+1, len(messages))
                     if (messages[j]["phase"] != "prepare") == work and messages[j]["role"] != msg["role"]
                     and msg.get("to") in (None, messages[j]["role"])]
        matches = [j+1 for j in following if messages[j].get("to") == msg["role"]
                   or len(terms(t) & terms(texts[j])) >= 2]
        flags = []
        if any(messages[j]["text"] == msg["text"] for j in earlier):
            flags.append("exact repeat")
        elif len(t.split()) >= 5 and any(SequenceMatcher(None, texts[j], t, autojunk=False).ratio() >= .85
                                        for j in earlier):
            flags.append("near repeat")
        if len(t.split()) >= 5 and any(texts[j].split()[:4] == t.split()[:4] for j in earlier):
            flags.append("repeated opening")
        if GENERIC.fullmatch(t):
            flags.append("generic acknowledgement")
        if work and EDIT.search(t) and not msg.get("changed"):
            flags.append("progress words without new source")
        question, suggestion = "?" in msg["text"], bool(work and REQUEST.search(t))
        if (question or suggestion) and not matches:
            flags.append("no matching follow-up")
        if any(messages[j]["role"] == msg["role"] and len(terms(t) & terms(texts[j])) >= 3
               and bool(NEGATIVE.search(t)) != bool(NEGATIVE.search(texts[j])) for j in earlier):
            flags.append("possible reversal")
        results.append(dict(index=i+1, flags=flags, question=question, suggestion=suggestion,
                            candidates=matches, later=bool(following)))
    return results


def audit(rows, department):
    messages, issues = public(rows, department)
    reservations = [e for e in rows if e["kind"] == "reservation"]
    response_ids = [e["id"] for e in rows if e["kind"] == "response" and "id" in e]
    keys = [tuple(e["key"]) for e in reservations]
    prompts = [e["request_sha256"] for e in reservations]
    return dict(messages=messages, screens=screen(messages), mismatches=issues,
                counts=dict(Counter(m["role"] for m in messages)),
                duplicate_slots=len(keys)-len(set(keys)), duplicate_prompts=len(prompts)-len(set(prompts)),
                duplicate_ids=len(response_ids)-len(set(response_ids)))
