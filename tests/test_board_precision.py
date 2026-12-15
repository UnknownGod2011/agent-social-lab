from itertools import pairwise

import pytest

from scripts.board_precision import MAXIMUM, BITS, bucket, encode


def test_precision_boundaries_and_signs():
    for m in MAXIMUM.values():
        for mode in ("linear", "log"):
            previous = [0] * m
            for k in BITS:
                codes = [bucket(x, m, k, mode) for x in range(1, m+1)]
                assert codes[0] == 0 and codes[-1] == 2**k - 1
                assert all(a <= b for a, b in pairwise(codes))
                assert [c // 2 for c in codes] == previous
                previous = codes
    assert encode((-1, 0, 9, 4), 0, "log") == ((-1, 0), (0, 0), (1, 0), (1, 0))
    assert bucket(4, 15, 1, "log") == 1
    with pytest.raises(ValueError):
        encode((1, 1, 1, 361), 1, "linear")
    with pytest.raises(ValueError):
        encode((1, 1, 1), 1, "linear")


def test_plan_bounds_use_no_costs_and_are_order_invariant():
    from scripts.board_precision import public_bounds

    quantities = (2, 4, 6, 7, 4, 4)
    x = (1, 2, 3, 4, 5, 0)
    y = (0, 2, 3, 4, 5, 0)
    # One changed lot, one exclusive supplier and one shared threshold crossing.
    # X-Y may add 140 + 60 + 45. Y-X may add 140 + 35.
    expect = dict(finance=245, logistics=35, quality=55, operations=60)
    assert public_bounds((x, y), quantities) == public_bounds((y, x), quantities) == expect
    z = (2, 1, 3, 4, 5, 0)
    assert public_bounds((x, z), quantities)["finance"] == 325
    assert public_bounds((x, z), (2, 2, 6, 7, 4, 4))["finance"] == 280


def test_bounds_cover_both_worlds_and_all_roles():
    from scripts.board_precision import SEED, public_bounds
    from scripts.audit_board import components
    from engine.board.pairs import make_pair

    for i in range(8):
        pair = make_pair(SEED, i)
        bounds = public_bounds(pair.plans, pair.cases[0].public["quantities"])
        for case in pair.cases:
            x, y = (components(case, p) for p in pair.plans)
            for role, limit in bounds.items():
                assert abs(x[role] - y[role]) <= limit <= MAXIMUM[role]
