"""Exploratory message-resolution audit, fixed before generating its new panel."""
from __future__ import annotations

from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine.board.pairs import PAIR_VERSION, digest, make_pair
from engine.procurement_v2 import ROLES, case_fingerprint
from scripts.audit_board import inspect_pair

SEED = 86540971
N = 192
BITS = (0, 1, 2, 3, 4)
# Public component ranges. Finance is bounded by 6*(220+60) minus 6*(80-45).
MAXIMUM = {"finance": 1470, "logistics": 210, "quality": 330, "operations": 360}


@lru_cache(maxsize=None)
def bucket(size: int, maximum: int, bits: int, mode: str) -> int:
    """Positive integers 1..M split into up to 2^k bins, indexed from zero.

    Compare powers exactly to avoid floating-point ties at logarithmic boundaries.
    """
    if not (0 < size <= maximum and bits in BITS and mode in ("linear", "log")):
        raise ValueError("Invalid quantizer input")
    bins = 2 ** bits
    if mode == "linear":
        return (size - 1) * bins // maximum
    return sum(size ** bins >= (maximum + 1) ** edge for edge in range(1, bins))


def encode(deltas: tuple[int, ...], bits: int, mode: str) -> tuple:
    return tuple((0, 0) if d == 0 else
                 ((1 if d > 0 else -1), bucket(abs(d), MAXIMUM[r], bits, mode))
                 for r, d in zip(ROLES, deltas, strict=True))


def panel():
    ids, collisions, by_role, discordance = [], Counter(), {r: Counter() for r in ROLES}, Counter()
    for index in range(N):
        pair = make_pair(SEED, index)
        ids.extend(case_fingerprint(case) for case in pair.cases)
        margins = [tuple(w["costs"][0][r] - w["costs"][1][r] for r in ROLES)
                   for w in inspect_pair(pair)]
        if not sum(margins[0]) < 0 < sum(margins[1]):
            raise ValueError("Required opposite winners")
        outcomes = {}
        for mode in ("linear", "log"):
            for bits in BITS:
                key = f"{mode}_{bits}"
                x, y = (encode(d, bits, mode) for d in margins)
                outcomes[key] = int(x == y)
        collisions.update(outcomes)
        by_role[pair.owner].update(outcomes)
        a, b = outcomes["linear_2"], outcomes["log_2"]
        discordance[("both" if a and b else "linear_only" if a else "log_only" if b else "neither")] += 1
    if len(set(ids)) != 2 * N or sum(discordance.values()) != N:
        raise ValueError("Incomplete or duplicate cases")
    return dict(status="development software audit, no LLM responses", generator=PAIR_VERSION,
                seed=SEED, pairs=N, indices=[0, N-1], case_hashes_sha256=digest(ids),
                collisions=collisions, by_changed_role=by_role, two_bit_collisions=discordance)


if __name__ == "__main__":
    print(json.dumps(panel(), indent=2, sort_keys=True))
