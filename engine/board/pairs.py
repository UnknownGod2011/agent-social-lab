"""Controlled evidence reversals. No provider or treatments enter selection."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import random

from engine.procurement_v2 import (
    Case, GenerationError, MIN_OBJECTIVE_SPREAD, ROLES, enumerate_oracle, evaluate_submission,
    generate_case, role_view,
)

PAIR_VERSION = "feasible-pairs.1"
# Values in the original lot-level support. Both plans must remain legal.
FIELDS = {
    "finance": ("base_quotes", 80, 220),
    "logistics": ("shipping_costs", 5, 40),
    "quality": ("quality_costs", 5, 60),
    "operations": ("disruption_costs", 5, 65),
}
OPTIONS = ("X", "Y")
NOTES = (None, "X", "Y")
Plan = tuple[int, ...]


def digest(obj) -> str:
    data = json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode()).hexdigest()


def stream(seed: int, index: int, purpose: str) -> random.Random:
    return random.Random(digest([PAIR_VERSION, seed, index, purpose]))


@dataclass(frozen=True)
class Pair:
    """Controller only. Cases are ordered by winner, never by execution order."""

    owner: str
    fact: str
    cases: tuple[Case, Case]
    plans: tuple[Plan, Plan]
    attempts: int

    def shortlist(self) -> dict[str, list[int]]:
        return {name: list(plan) for name, plan in zip(OPTIONS, self.plans)}


def verify(pair: Pair) -> None:
    """Reject ambiguous winners, correlated edits and feasibility shortcuts."""
    diffs = []
    left, right = pair.cases
    if left.public != right.public or left.provenance or right.provenance:
        raise ValueError("Unexpected public or provenance difference")
    for role in ROLES:
        a, b = (role_view(c, role)["facts"] for c in pair.cases)
        if a.keys() != b.keys():
            raise ValueError("Mismatched fact schema")
        diffs.extend((role, key) for key in a if a[key] != b[key])
    if diffs != [(pair.owner, pair.fact)] or pair.plans[0] == pair.plans[1]:
        raise ValueError("Expected one private edit and two distinct plans")
    for case, winner in zip(pair.cases, pair.plans):
        oracle = enumerate_oracle(case)
        if (oracle.optimal_allocations != (winner,)
                or oracle.Cmax - oracle.Cstar < MIN_OBJECTIVE_SPREAD):
            raise ValueError("Invalid optimum or cost range")
        for plan in pair.plans:
            if not evaluate_submission(case, {"allocation": list(plan)}, oracle=oracle)["feasible"]:
                raise ValueError("Shortlist must be feasible in both worlds")


def make_pair(seed: int, index: int, *, max_attempts: int = 120) -> Pair:
    """Fixed bounded search, independent streams for cases, perturbations and labels."""
    if any(type(x) is not int or x < 0 for x in (seed, index)) or (
            type(max_attempts) is not int or not 1 <= max_attempts <= 120):
        raise ValueError("Expected nonnegative integer seed/index and 1..120 attempts")
    owner = ROLES[index % 4]
    name, low, high = FIELDS[owner]
    difficulty = ("medium", "hard")[(index // 4) % 2]
    rng = stream(seed, index, "edits")
    swap = stream(seed, index, "labels").getrandbits(1)
    for attempt in range(1, max_attempts + 1):
        # An attempt's case does not depend on rejection counts in other blocks.
        original = generate_case(digest([PAIR_VERSION, seed, index, attempt]),
                                 split="development", difficulty=difficulty)
        edges = list(enumerate(enumerate_oracle(original).canonical_optimum))
        rng.shuffle(edges)
        for lot, supplier in edges:
            # Sample two different values in support, without telling agents which
            # edge, direction or role changed. Reject both trivial ties and vetoes.
            values = sorted(rng.sample(range(low, high + 1), 2))
            cases = [Case(original.public, original.private) for _ in values]
            for case, value in zip(cases, values):
                case.private[owner][name][lot][supplier] = value
            oracles = [enumerate_oracle(c) for c in cases]
            if any(len(o.optimal_allocations) != 1 or o.feasible_count < 2
                   or o.Cmax - o.Cstar < MIN_OBJECTIVE_SPREAD for o in oracles):
                continue
            plans = [o.canonical_optimum for o in oracles]
            if plans[0] == plans[1]:
                continue
            if any(not evaluate_submission(c, {"allocation": list(p)}, oracle=o)["feasible"]
                   for c, o, p in zip(cases, oracles, reversed(plans))):
                continue
            if swap:
                cases.reverse()
                plans.reverse()
            fact = f"{owner}.{name}.lot-{lot+1}.supplier-{supplier+1}"
            pair = Pair(owner, fact, tuple(cases), tuple(plans), attempt)
            verify(pair)
            return pair
    raise GenerationError("No eligible pair within the development search bound")
