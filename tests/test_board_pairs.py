"""Independent reconstruction of the treatment-free shortlist and its audit."""
from dataclasses import replace

import pytest

from engine.board.pairs import FIELDS, make_pair, verify
from engine.procurement_v2 import ROLES, case_fingerprint, role_view
from scripts.audit_board import SEED, inspect_pair


@pytest.mark.parametrize("index", range(4))
def test_cross_world_design(index):
    p = make_pair(SEED, index)
    assert p.owner == ROLES[index]
    assert p == make_pair(SEED, index)
    assert len({case_fingerprint(c) for c in p.cases}) == 2
    views = {r: [role_view(c, r) for c in p.cases] for r in ROLES}
    assert [r for r, (x, y) in views.items() if x != y] == [p.owner]
    a, b = views[p.owner]
    assert [k for k in a["facts"] if a["facts"][k] != b["facts"][k]] == [p.fact]
    assert all(FIELDS[p.owner][1] <= v["facts"][p.fact] <= FIELDS[p.owner][2] for v in (a, b))
    for i, world in enumerate(inspect_pair(p)):
        x, y = world["costs"]
        assert (sum(x.values()) < sum(y.values())) == (i == 0)
    with pytest.raises(ValueError):
        verify(replace(p, plans=p.plans[::-1]))
    with pytest.raises(ValueError):
        verify(replace(p, fact="wrong"))
    p.cases[0].private["finance"]["fixed_fees"][0] += 1
    with pytest.raises(ValueError):
        verify(p)


def test_pair_bounds_and_projection():
    for args in [(True, 0), (-1, 0), (1, -1), (1, 1.5)]:
        with pytest.raises(ValueError):
            make_pair(*args)
    p = make_pair(SEED, 0)
    p.shortlist()["X"][0] = -1
    assert p.plans[0][0] != -1


def test_explorer_uses_the_independently_scored_development_export():
    import json
    from scripts.audit_board import ROOT, demo
    public = json.loads((ROOT / "web/src/board-demo.json").read_text())
    assert public == json.loads(json.dumps(demo()))
    assert public["status"] == "synthetic"
