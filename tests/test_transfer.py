"""The responder sees only the current task and its own late requirements."""
import json

import pytest

from engine.webstudy import BRIEFS, CONTRACTS, ROLES, STARTER, digest, run_team, schedule
from scripts import audit_webstudy, website_lab


@pytest.mark.parametrize("brief, initial, hidden, selectors", [
    ("transfer", ("#am", "#pm"),
     ("transfer", "move", "destination", "duplicate", "rejected", "#status", ".seats"),
     {"frontend": ("button.move",), "design": ("#status",)}),
    ("holds", ("#name", "#reserve", "#cancel", "#bookings", "#seats"),
     ("hold", "confirm", "pending", "minute", "clock", "expir", "#advance"),
     {"frontend": ("#advance", "#minute", "#hold", "#confirm"), "design": ("#pending",),
      "backend": ("exactly three simulated minutes",), "qa": ("expired holds cannot",)}),
])
@pytest.mark.parametrize("department", list("ABCD"))
def test_pilot_boundary_and_ownership(department, brief, initial, hidden, selectors):
    cards = BRIEFS[brief]["change"]
    seen = {}
    for cell in schedule(1512, development=False):
        if cell["brief"] != brief or cell["department"] != department:
            continue
        snapshots = {}
        requests = []

        def answer(payload, cap):
            request = json.loads(payload)
            phase, role = request["phase"], request["role"]
            assert not {"slot", "mode", "department", "score", "seed"} & request.keys()
            if phase == "prepare":
                assert not {"contract", "brief", "change", "files"} & request.keys()
                assert "session" not in payload and "booking" not in payload
                return '{"text":"Ready"}'
            assert cap == 2500
            assert all(name in request["contract"] for name in initial), request["contract"]
            requests.append(request)
            if phase == "build":
                assert "change" not in request and not snapshots
                for clue in hidden:
                    assert clue not in payload.lower()
            else:
                assert list(snapshots) == ["build"]
                owners = list(ROLES) if cell["mode"] == "shared" else [role]
                assert len(request["change"]) == len(owners)
                for who, card in cards.items():
                    assert (card in payload) == (who in owners)
                for owner, clues in selectors.items():
                    for clue in clues:
                        assert (clue in payload) == (owner in owners), (role, clue)
            return json.dumps(dict(text="OK", to=None, source=role + phase))

        run_team(cell, answer, snapshots.__setitem__)
        for phase, files in snapshots.items():
            assert files == {**STARTER, **{r["file"]: owner + phase for owner, r in ROLES.items()}}
        seen[cell["mode"]] = requests

    assert len(seen["shared"]) == len(seen["split"]) == 16
    assert seen["shared"][:8] == seen["split"][:8]
    for index in (8, 12):
        union = {r["change"][0] for r in seen["split"][index:index + 4]}
        assert len(union) == 4
        assert all(set(r["change"]) == union for r in seen["shared"][index:index + 4])


def test_pilot_manifest_binds_contract_before_audit(tmp_path, monkeypatch):
    # Exercise the real manifest and Git audit on one slot, without creating 48 repos.
    cell = schedule(1512, development=False)[0]
    for module in (website_lab, audit_webstudy):
        monkeypatch.setattr(module, "schedule", lambda *args, **kwargs: [dict(cell)])
    target = tmp_path / "transfer"
    manifest = website_lab.prepare(target, 1512, pilot=True)
    assert manifest["contracts_sha256"] == digest(CONTRACTS)
    assert audit_webstudy.audit(target)["repositories"] == 1
    monkeypatch.setitem(CONTRACTS["transfer"], "initial", "drift")
    with pytest.raises(ValueError, match="Pilot contract drift"):
        audit_webstudy.audit(target)
