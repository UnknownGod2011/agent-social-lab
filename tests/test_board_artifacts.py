"""Check the typeset evidence against versioned outputs, without regenerating panels."""
import json
from pathlib import Path
import re

import pytest

from engine.procurement_v2 import ROLES

ROOT = Path(__file__).resolve().parents[1]
TEX = (ROOT / "research/manuscript/paper.tex").read_text(encoding="utf-8")


def artifact(name):
    path = ROOT / f"research/validation/board-{name}-2026-12-15.json"
    return json.loads(path.read_text(encoding="utf-8"))


def table(label, expected):
    rows = [line.split("&")[1:] for line in TEX.splitlines() if line.split("&")[0].strip() == label]
    assert len(rows) == 1, label
    actual = [float(re.sub(r"[^0-9.]", "", cell)) for cell in rows[0]]
    assert actual == expected, label


def test_panel_identities_and_example():
    first, precision, sensitivity, follow = (artifact(name) for name in
                                              ("audit", "precision", "sensitivity", "clarification"))
    assert len({item["case_hashes_sha256"] for item in (first, precision, follow)}) == 3
    assert precision["case_hashes_sha256"] == sensitivity["case_hashes_sha256"]
    assert first["pair_count"] == 128 and precision["pairs"] == 192 and follow["pairs"] == 160
    assert first["pairs_with_identical_role_preferences"] == 75
    assert sum(first["identical_preferences_by_owner"].values()) == 75
    assert "181/256" in TEX and "75 of 128" in TEX
    demo = json.loads((ROOT / "web/src/board-demo.json").read_text())["cards"][3]
    assert [x["value"] for x in demo["worlds"]] == [23, 55]
    assert [x["feasibleCount"] for x in demo["worlds"]] == [94, 94]
    assert [sum(c.values()) for x in demo["worlds"] for c in x["costs"]] == [1256, 1285, 1288, 1285]


def test_manuscript_vote_rules():
    report = artifact("audit")
    labels = dict(always_X="Always X", majority="Majority, group ties to X",
                  majority_tie_Y="Majority, group ties to Y", signed_differences="Sum four signed differences")
    labels.update({r: f"{r.title()} subtotal only" for r in ROLES})
    assert labels.keys() == report["worlds_correct"].keys()
    for key, label in labels.items():
        table(label, [report["worlds_correct"][key], report["both_correct"][key]])


@pytest.mark.parametrize("mode,label", [("linear", "Linear"), ("log", "Logarithmic")])
def test_manuscript_curve_and_table(mode, label):
    fixed, tight = artifact("precision"), artifact("sensitivity")
    for panel in (fixed, tight):
        assert sum(panel["two_bit_collisions"].values()) == panel["pairs"]
        series = [panel["collisions"][f"{mode}_{i}"] for i in range(5)]
        assert ", ".join(map(str, series[:-1])) + " and " + str(series[-1]) in TEX
        if panel is fixed:
            assert "--".join(f"({i},{v})" for i, v in enumerate(series)) in TEX
            table(label, [panel["by_changed_role"][r][f"{mode}_2"] for r in ROLES] + [series[2]])


def test_clarification_comparators():
    panel = artifact("clarification")
    labels = dict(no_query="No question", uniform_expectation="Random (expected)", widest="Widest range")
    labels.update({r: r.title() for r in ROLES})
    for mode in ("log", "linear"):
        data = panel[mode]
        assert sum(data["recipients"].values()) == panel["cases"]
        outcomes = data["outcomes"]
        assert labels.keys() == outcomes.keys()
        assert not any(row["wrong_certificates"] for row in outcomes.values())
        for role in ROLES:
            assert (outcomes["widest"]["certified"] - outcomes[role]["certified"]
                    == data["discordance"][role]["widest_only"] - data["discordance"][role]["fixed_only"])
        for measure, value in outcomes["uniform_expectation"].items():
            assert value == sum(outcomes[r][measure] for r in ROLES) / 4
    for key, label in labels.items():
        expected = [panel[mode]["outcomes"][key][m] for mode in ("log", "linear")
                    for m in ("certified", "midpoint_X", "midpoint_Y")]
        # Table 1 uses the same role names. Match only rows with six numeric columns.
        lines = [line for line in TEX.splitlines() if line.startswith(label+" &") and line.count("&") == 6]
        assert len(lines) == 1
        assert [float(re.sub(r"[^0-9.]", "", c)) for c in lines[0].split("&")[1:]] == expected
