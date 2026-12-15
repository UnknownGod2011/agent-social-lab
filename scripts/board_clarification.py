"""One follow-up to a compact workboard. Software-only development audit."""
from __future__ import annotations

from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine.board.pairs import digest, make_pair
from engine.procurement_v2 import ROLES, case_fingerprint
from scripts.audit_board import inspect_pair
from scripts.board_precision import bucket, encode, public_bounds

SEED, N = 128973461, 160
Interval = tuple[int, int]


@lru_cache(maxsize=None)
def endpoints(bound: int, code: int, mode: str) -> Interval:
    compatible = [n for n in range(1, bound + 1) if bucket(n, bound, 2, mode) == code]
    if not compatible:
        raise ValueError("Empty magnitude interval")
    return compatible[0], compatible[-1]


def decode(messages, bounds, mode) -> tuple[Interval, ...]:
    out = []
    for role, (sign, code) in zip(ROLES, messages, strict=True):
        if sign not in (-1, 0, 1) or (sign == 0 and code != 0):
            raise ValueError("Invalid sign or tie")
        lo, hi = endpoints(bounds[role], code, mode)
        out.append((lo, hi) if sign > 0 else (-hi, -lo) if sign < 0 else (0, 0))
    return tuple(out)


def recipient(board) -> int:
    return max(range(len(board)), key=lambda i: board[i][1] - board[i][0])


def decide(board, reply: tuple[int, int] | None = None) -> tuple:
    """Only the four intervals and, at most, one truthful answer enter here."""
    current = list(board)
    if reply is not None:
        i, value = reply
        if not 0 <= i < len(current) or not current[i][0] <= value <= current[i][1]:
            raise ValueError("Reply outside the initial interval")
        current[i] = (value, value)
    lo = sum(x for x, _ in current)
    hi = sum(y for _, y in current)
    certified = "X" if hi < 0 else "Y" if lo > 0 else None
    return certified, ("X" if lo+hi <= 0 else "Y"), ("X" if lo+hi < 0 else "Y")


def assess(mode: str, samples: list[tuple]) -> dict:
    strategies = ("no_query", "widest", *ROLES)
    scores = {name: Counter(dict(certified=0, wrong_certificates=0, midpoint_X=0, midpoint_Y=0))
              for name in strategies}
    discordance = {r: dict(widest_only=0, fixed_only=0) for r in ROLES}
    counts = Counter(dict.fromkeys(ROLES, 0))
    possible = collisions = 0
    for bounds, versions in samples:
        messages = [encode(d, 2, mode, bounds) for d in versions]
        collisions += messages[0] == messages[1]
        for report, values in zip(messages, versions, strict=True):
            board = decode(report, bounds, mode)
            chosen = recipient(board)
            counts[ROLES[chosen]] += 1
            actions = {"no_query": decide(board), "widest": decide(board, (chosen, values[chosen]))}
            # The four counterfactual answers enter evaluation only after the selection.
            actions.update({r: decide(board, (i, values[i])) for i, r in enumerate(ROLES)})
            truth = "X" if sum(values) < 0 else "Y"
            for name, (winner, tie_x, tie_y) in actions.items():
                scores[name].update(certified=int(winner is not None),
                                    wrong_certificates=int(winner is not None and winner != truth),
                                    midpoint_X=int(tie_x == truth), midpoint_Y=int(tie_y == truth))
                if winner is not None and (winner != truth or tie_x != winner or tie_y != winner):
                    raise ValueError("Unsound certificate")
            possible += any(actions[r][0] is not None for r in ROLES)
            for role in ROLES:
                fixed, widest = actions[role][0] is not None, actions["widest"][0] is not None
                discordance[role]["widest_only"] += int(widest and not fixed)
                discordance[role]["fixed_only"] += int(fixed and not widest)
    scores["uniform_expectation"] = {k: sum(scores[r][k] for r in ROLES) / 4 for k in scores["widest"]}
    return dict(colliding_pairs=collisions, outcomes=scores, recipients=counts,
                hindsight_certifiable=possible, discordance=discordance)


def audit():
    ids, samples = [], []
    for index in range(N):
        pair = make_pair(SEED, index)
        ids.extend(case_fingerprint(c) for c in pair.cases)
        bounds = public_bounds(pair.plans, pair.cases[0].public["quantities"])
        worlds = inspect_pair(pair)
        values = [tuple(w["costs"][0][r] - w["costs"][1][r] for r in ROLES) for w in worlds]
        if not sum(values[0]) < 0 < sum(values[1]):
            raise ValueError("Wrong cost ordering")
        samples.append((bounds, values))
    if len(set(ids)) != 2*N:
        raise ValueError("Duplicate cases")
    return dict(status="software audit only, no LLM responses", seed=SEED, indices=[0, N-1],
                pairs=N, cases=len(ids), case_hashes_sha256=digest(ids),
                log=assess("log", samples), linear=assess("linear", samples))


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True))
