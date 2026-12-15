from itertools import product

import pytest

from engine.procurement_v2 import ROLES
from scripts.board_clarification import assess, decide, decode, recipient
from scripts.board_precision import encode


@pytest.mark.parametrize("mode", ["linear", "log"])
def test_decode_complete_fibers(mode):
    bounds = dict.fromkeys(ROLES, 60)
    for n in range(-60, 61):
        messages = encode((n,)*4, 2, mode, bounds)
        candidates = [x for x in range(-60, 61) if encode((x,)*4, 2, mode, bounds) == messages]
        assert decode(messages, bounds, mode) == ((min(candidates), max(candidates)),)*4


def test_ambiguity_and_certification():
    board = ((-9, -4), (3, 7), (0, 0), (1, 2))
    assert decide(board) == (None, "X", "Y")
    assert recipient(board) == 0
    assert recipient(((1, 3), (-4, -2), (0, 0), (0, 1))) == 0
    for values in product(*(range(lo, hi+1) for lo, hi in board)):
        for i in range(4):
            winner = decide(board, (i, values[i]))[0]
            if winner:
                assert (winner == "X" and sum(values) < 0) or (winner == "Y" and sum(values) > 0)
    with pytest.raises(ValueError):
        decide(board, (1, -2))
    assert decide(((0, 0), (-8, -4), (1, 1), (2, 2))) == ("X", "X", "X")


def test_selection_invariant_to_outcome_order():
    bounds = dict.fromkeys(ROLES, 60)
    values = [(-25, 12, 4, 8), (-21, 12, 4, 8)]
    for mode in ("linear", "log"):
        data = assess(mode, [(bounds, values)])
        assert data == assess(mode, [(bounds, values[::-1])])
        scores = data["outcomes"]
        assert scores["uniform_expectation"]["certified"] == sum(
            scores[r]["certified"] for r in ROLES) / 4
        assert sum(data["recipients"].values()) == 2
