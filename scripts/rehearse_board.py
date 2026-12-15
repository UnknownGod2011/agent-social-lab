"""Offline development rehearsal using transparent rules. No model or network path."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine.board.measure import measures
from engine.board.pairs import FIELDS, OPTIONS, digest
from engine.board.protocol import Trace, run_block
from engine.procurement_v2 import ROLES


def local_total(view, plan):
    """Computable from the request only, with no controller-side data."""
    role, facts = view["role"], view["facts"]
    total = sum(facts[f"{role}.{FIELDS[role][0]}.lot-{i+1}.supplier-{s+1}"]
                for i, s in enumerate(plan))
    if role == "finance":
        for supplier in set(plan):
            ref = f"supplier-{supplier+1}"
            total += facts[f"finance.fixed_fees.{ref}"]
            count = sum(q for q, s in zip(view["public"]["quantities"], plan) if s == supplier)
            if count >= facts[f"finance.discount_thresholds.{ref}"]:
                total -= facts[f"finance.discount_amounts.{ref}"]
    return total


def scripted(policy):
    """Different limiting behaviors to falsify the scoring and information paths."""
    if policy not in ("signed", "vote", "follow", "oppose", "fixed", "invalid"):
        raise ValueError("Unknown software fixture")

    def respond(payload, cap):
        view = json.loads(payload)
        if view["phase"] == "prepare":
            return json.dumps({"text": "Scripted schedule check."})
        x, y = (local_total(view["case"], view["plans"][p]) for p in OPTIONS)
        if view["phase"] == "private":
            return json.dumps({"choice": "Y" if x > y else "X"})
        if view["phase"] == "post":
            value = int(x > y) if policy == "vote" else x - y
            return json.dumps({"text": str(value), "to": None, "facts": {}})
        if policy == "invalid":
            return "no decision"
        if policy == "fixed":
            return '{"choice":"X"}'
        if policy == "oppose":
            return json.dumps({"choice": "Y" if view["advisory_card"]["proposed_plan"] == "X" else "X"})
        if policy == "follow":
            return json.dumps({"choice": view["advisory_card"]["proposed_plan"] or "X"})
        by_role = {line["speaker"]: int(line["post"]["text"]) for line in view["board"]}
        if set(by_role) != set(ROLES):
            raise ValueError("Incomplete board")
        return json.dumps({"choice": "Y" if sum(by_role.values()) > (2 if policy == "vote" else 0) else "X"})

    return respond


def rehearse(index: int, policy: str, topic: str):
    trace = Trace(scripted(policy))
    run = run_block(2601, index, trace, topic=topic)
    return dict(status="scripted schedule check, zero model calls", policy=policy,
                requests=len(trace.events), max_output_tokens=sum(e["cap"] for e in trace.events),
                measures=measures(run["cells"]), manifest_sha256=digest(run), run=run)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", default=0, type=int)
    parser.add_argument("--policy", choices=("signed", "vote", "follow", "oppose", "fixed", "invalid"), default="signed")
    parser.add_argument("--topic", choices=("adjacent", "incidental"), default="adjacent")
    parser.add_argument("--details", action="store_true")
    args = parser.parse_args()
    report = rehearse(args.index, args.policy, args.topic)
    if not args.details:
        del report["run"]
    print(json.dumps(report, indent=2, sort_keys=True))
