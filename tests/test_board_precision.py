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
