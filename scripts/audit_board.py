"""Deterministic development audit. Use --demo for the public teaching fixtures."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine.board.pairs import FIELDS, OPTIONS, PAIR_VERSION, Pair, digest, make_pair
from engine.board.protocol import team_roles
from engine.procurement_v2 import ROLES, case_fingerprint, enumerate_oracle, evaluate_submission
from scripts.validate_procurement_v2 import reference_oracle, reference_values

SEED = 2601
COUNT = 128


def components(case, plan):
    """The four values can each be computed from a single role's legal view."""
    result = {r: sum(case.private[r][FIELDS[r][0]][lot][s] for lot, s in enumerate(plan)) for r in ROLES}
    f = case.private["finance"]
    for s in set(plan):
        total = sum(q for q, selected in zip(case.public["quantities"], plan) if selected == s)
        result["finance"] += f["fixed_fees"][s]
        if total >= f["discount_thresholds"][s]:
            result["finance"] -= f["discount_amounts"][s]
    return result


def inspect_pair(pair: Pair) -> list:
    worlds = []
    for i, case in enumerate(pair.cases):
        ref, exact = reference_oracle(case), enumerate_oracle(case)
        if (ref.minimum, ref.maximum, ref.feasible_count, ref.optima, ref.worst) != (
                exact.Cstar, exact.Cmax, exact.feasible_count,
                tuple(sorted(exact.optimal_allocations)), tuple(sorted(exact.worst_allocations))):
            raise ValueError("Independent solver disagreement")
        costs = [components(case, plan) for plan in pair.plans]
        for j, plan in enumerate(pair.plans):
            target = reference_values(case, plan)
            result = evaluate_submission(case, {"allocation": list(plan)}, oracle=exact)
            if not (target["feasible"] and result["feasible"] and
                    sum(costs[j].values()) == target["cost"] == result["cost"] and
                    result["optimal"] == (j == i) and ref.optima == (pair.plans[i],)):
                raise ValueError("Independent allocation disagreement")
        worlds.append({"costs": costs, "feasibleCount": ref.feasible_count})
    return worlds


def audit(count: int = COUNT) -> dict:
    if count < 1:
        raise ValueError("Positive count required")
    hashes, wins, both, owners, attempts, lots = [], Counter(), Counter(), Counter(), Counter(), Counter()
    group = {role: Counter() for role in ROLES}
    unchanged = Counter()
    votes_tied = 0
    for i in range(count):
        pair = make_pair(SEED, i)
        owners[pair.owner] += 1
        attempts[pair.attempts] += 1
        lots[sum(x != y for x, y in zip(*pair.plans))] += 1
        local = Counter()
        signs = []
        for winner, (case, data) in enumerate(zip(pair.cases, inspect_pair(pair))):
            hashes.append(case_fingerprint(case))
            x, y = data["costs"]
            # No role sees the identity of the pivotal fact. Ties always choose X.
            delta = {r: x[r] - y[r] for r in ROLES}
            signs.append(tuple((v > 0) - (v < 0) for v in delta.values()))
            choices = {r: int(delta[r] > 0) for r in ROLES}
            votes = sum(choices.values())
            votes_tied += int(votes == 2)
            choices.update(always_X=0, majority=int(votes > 2), majority_tie_Y=int(votes >= 2),
                           signed_differences=int(sum(delta.values()) > 0))
            for method, chosen in choices.items():
                local[method] += int(chosen == winner)
        if signs[0] == signs[1]:
            unchanged[pair.owner] += 1
        wins.update(local)
        both.update({m: int(n == 2) for m, n in local.items()})
        group[pair.owner].update({m: int(n == 2) for m, n in local.items()})
    if len(set(hashes)) != 2 * count:
        raise ValueError("Repeated development case")
    return {
        "version": PAIR_VERSION, "status": "software audit only, no model observations",
        "seed": SEED, "indices": [0, count - 1], "pair_count": count, "unique_cases": len(hashes),
        "case_hashes_sha256": digest(hashes), "checked_shortlist_entries": 4 * count,
        "pairs_with_identical_role_preferences": sum(unchanged.values()),
        "identical_preferences_by_owner": unchanged, "majority_tie_worlds": votes_tied,
        "owner_counts": owners, "candidate_attempts_until_acceptance": attempts,
        "lots_that_differ_between_plans": lots, "worlds_correct": wins, "both_correct": both,
        "both_correct_by_owner": group,
    }


def demo():
    # First four indices, one per role. Same interval decoder as the follow-up audit.
    from scripts.board_clarification import decode
    from scripts.board_precision import encode, public_bounds
    cards = []
    for index in range(4):
        pair = make_pair(SEED, index)
        worlds = inspect_pair(pair)
        bounds = public_bounds(pair.plans, pair.cases[0].public["quantities"])
        for world in worlds:
            x, y = world["costs"]
            values = tuple(x[r] - y[r] for r in ROLES)
            world["ranges"] = {mode: decode(encode(values, 2, mode, bounds), bounds, mode)
                               for mode in ("linear", "log")}
        field, lot, supplier = pair.fact.split(".")[1:]
        row, column = int(lot[4:]) - 1, int(supplier[9:]) - 1
        for case, data in zip(pair.cases, worlds):
            data["value"] = case.private[pair.owner][field][row][column]
        cards.append(dict(owner=pair.owner, advisor=team_roles(pair.owner, index)[1], field=field, lot=row + 1, supplier=column + 1,
                          plans=[[s + 1 for s in plan] for plan in pair.plans], worlds=worlds))
    return {"version": PAIR_VERSION, "status": "synthetic", "labels": OPTIONS, "cards": cards}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--count", type=int, default=COUNT)
    args = parser.parse_args()
    print(json.dumps(demo() if args.demo else audit(args.count), indent=2, sort_keys=True))
