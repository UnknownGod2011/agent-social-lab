"""Charter-derived tests independent of production evaluator implementation."""
from __future__ import annotations

import copy
from dataclasses import FrozenInstanceError
from itertools import product
import json
from pathlib import Path
import subprocess
import sys

import pytest

from engine.procurement_v2 import (
    Case,
    enumerate_oracle,
    evaluate_submission,
    generate_block,
    generate_case,
    role_view,
)
from scripts.validate_procurement_v2 import (
    ROLES,
    SPLITS,
    audit_fixture_grid,
    reference_facts,
    reference_oracle,
    reference_values,
)


def hand_case(*, restricted=False):
    """A fully explicit case; no generator/evaluator helpers create fixtures."""
    matrix = lambda value: [[value for _ in range(6)] for _ in range(6)]
    public = {
        "lots": [f"lot-{i + 1}" for i in range(6)],
        "suppliers": [f"supplier-{s + 1}" for s in range(6)],
        "quantities": [1] * 6,
        "deadlines": [8] * 6,
        "defect_limits_bps": [100] * 6,
        "budget": 10_000,
        "risk_limit": 1_000,
        "max_lots_per_supplier": 2,
    }
    private = {
        "finance": {
            "base_quotes": [[20 + (i + 1) * (s + 1) for s in range(6)] for i in range(6)],
            "fixed_fees": [0] * 6,
            "discount_amounts": [0] * 6,
            "discount_thresholds": [10] * 6,
        },
        "logistics": {
            "delivery_days": matrix(0),
            "shipping_costs": matrix(2),
            "shipping_compatible": [[s in (i, (i + 1) % 6) or not restricted for s in range(6)] for i in range(6)],
        },
        "quality": {"defect_bps": matrix(0), "quality_costs": matrix(3), "certified": matrix(True)},
        "operations": {"capacities": [6] * 6, "risk_scores": [1, 2, 3, 4, 5, 6], "disruption_costs": matrix(4)},
    }
    return Case(public, private)


def discount_case():
    case = hand_case()
    public, private = copy.deepcopy(case.public), copy.deepcopy(case.private)
    # Recompute constants in the constructor after changing public quantities.
    public.pop("counterfactual_defaults")
    public.update(quantities=[3, 4, 1, 1, 1, 1], budget=60, risk_limit=24)
    finance = private["finance"]
    finance["base_quotes"] = [[10] * 6 for _ in range(6)]
    finance["base_quotes"][0][0], finance["base_quotes"][0][1] = 120, 5
    finance["fixed_fees"] = [3, 2, 0, 0, 0, 0]
    finance["discount_amounts"] = [140, 0, 0, 0, 0, 0]
    finance["discount_thresholds"] = [7, 99, 99, 99, 99, 99]
    private["logistics"]["shipping_costs"] = [[0] * 6 for _ in range(6)]
    allowed = ({0, 1}, {0}, {2}, {3}, {4}, {5})
    private["logistics"]["shipping_compatible"] = [[s in allowed[i] for s in range(6)] for i in range(6)]
    private["quality"]["quality_costs"] = [[2] * 6 for _ in range(6)]
    private["operations"].update(capacities=[7, 10, 10, 10, 10, 10], risk_scores=[4, 1, 2, 3, 5, 6],
                                 disruption_costs=[[3] * 6 for _ in range(6)])
    return Case(public, private)


def tied_case():
    case = hand_case()
    case.private["finance"]["base_quotes"] = [[10] * 6 for _ in range(6)]
    case.private["finance"]["base_quotes"][0][2] = 20
    for role, field in (("logistics", "shipping_costs"), ("quality", "quality_costs"), ("operations", "disruption_costs")):
        case.private[role][field] = [[0] * 6 for _ in range(6)]
    allowed = ({0, 1, 2}, {3}, {4}, {3}, {4}, {5})
    case.private["logistics"]["shipping_compatible"] = [[s in allowed[i] for s in range(6)] for i in range(6)]
    return case


def assert_exact_oracle(case):
    expected, actual = reference_oracle(case), enumerate_oracle(case)
    assert (actual.Cstar, actual.Cmax, actual.feasible_count) == (expected.minimum, expected.maximum, expected.feasible_count)
    assert actual.optimal_allocations == expected.optima
    assert actual.worst_allocations == expected.worst
    assert actual.canonical_optimum == expected.optima[0]
    return expected, actual


def test_discount_can_rescue_an_over_budget_prefix_and_is_charged_once():
    case = discount_case()
    assert case.private["finance"]["base_quotes"][0][0] > case.public["budget"]
    allocation = (0, 0, 2, 3, 4, 5)
    expected = reference_values(case, allocation)
    # 120 + 10 + 4*10 + one fee 3 - one discount 140; six lot-level penalties 2+3.
    assert expected == {"feasible": True, "spend": 33, "cost": 63, "risk": 24, "violations": ()}
    reference, oracle = assert_exact_oracle(case)
    assert (reference.minimum, reference.maximum, reference.feasible_count) == (63, 90, 2)
    result = evaluate_submission(case, {"allocation": list(allocation)}, oracle=oracle)
    assert (result["spend"], result["cost"], result["risk"], result["score"]) == (33, 63, 24, 100)
    assert result["optimal"] and result["feasible"]
    alternative = evaluate_submission(case, {"allocation": [1, 0, 2, 3, 4, 5]}, oracle=oracle)
    assert alternative["feasible"] and alternative["spend"] == case.public["budget"] == 60
    assert alternative["cost"] == 90 and alternative["score"] == 0


def test_exact_ties_include_every_optimum_and_worst_feasible_zero_is_distinct():
    case = tied_case()
    reference, oracle = assert_exact_oracle(case)
    assert reference.optima == ((0, 3, 4, 3, 4, 5), (1, 3, 4, 3, 4, 5))
    assert reference.worst == ((2, 3, 4, 3, 4, 5),)
    assert (reference.minimum, reference.maximum, reference.feasible_count) == (60, 70, 3)
    for allocation in reference.optima:
        result = evaluate_submission(case, {"allocation": list(allocation)}, oracle=oracle)
        assert result["optimal"] and result["score"] == 100 and result["regret"] == 0
    worst = evaluate_submission(case, {"allocation": list(reference.worst[0])}, oracle=oracle)
    invalid = evaluate_submission(case, {"allocation": [5] * 6}, oracle=oracle)
    assert worst["score"] == invalid["score"] == 0
    assert worst["feasible"] and not invalid["feasible"]
    assert worst["regret"] == 10 and invalid["regret"] is None
    with pytest.raises(FrozenInstanceError):
        oracle.Cstar = 0
    assert isinstance(oracle.optimal_allocations, tuple)


@pytest.mark.parametrize("factory", [hand_case, discount_case, tied_case, lambda: generate_case(17, split="development")],
                         ids=["open", "discount-rescued-prefix", "tied-optima", "generated-development"])
def test_pruned_enumeration_matches_all_46656_raw_allocations(factory):
    case = factory()
    feasible = []
    for allocation in product(range(6), repeat=6):
        result = reference_values(case, allocation)
        if result["feasible"]:
            feasible.append((result["cost"], allocation))
    low, high = min(cost for cost, _ in feasible), max(cost for cost, _ in feasible)
    expected, oracle = assert_exact_oracle(case)
    assert expected.feasible_count == len(feasible)
    assert expected.minimum == low and expected.maximum == high
    assert expected.optima == tuple(allocation for cost, allocation in feasible if cost == low)
    assert expected.worst == tuple(allocation for cost, allocation in feasible if cost == high)
    if factory is hand_case:
        # Sum of multinomial counts for six assignments with every occupancy <= 2.
        assert oracle.feasible_count == 29_520


def test_all_numeric_hard_boundaries_are_inclusive_and_budget_excludes_penalties():
    case = hand_case()
    case.public.update(budget=223, risk_limit=6)
    case.private["operations"].update(capacities=[1] * 6, risk_scores=[1] * 6)
    case.private["logistics"]["delivery_days"] = [[8] * 6 for _ in range(6)]
    case.private["quality"]["defect_bps"] = [[100] * 6 for _ in range(6)]
    expected, oracle = assert_exact_oracle(case)
    allocation = list(range(6))
    actual = evaluate_submission(case, {"allocation": allocation}, oracle=oracle)
    assert actual["feasible"] and all(check["passed"] for check in actual["checks"])
    assert (actual["spend"], actual["cost"], actual["risk"]) == (223, 265, 6)
    assert actual["cost"] > case.public["budget"]
    assert expected.feasible_count == 720  # Capacities require a permutation.


@pytest.mark.parametrize("constraint", ["shipping_compatible", "certified", "defect_limit", "deadline",
                                        "capacity", "lot_count", "risk_limit", "budget"])
def test_each_hard_violation_gets_zero_with_a_source_linked_reason(constraint):
    case = hand_case()
    allocation = list(range(6))
    if constraint == "shipping_compatible":
        case.private["logistics"]["shipping_compatible"][0][0] = False
    elif constraint == "certified":
        case.private["quality"]["certified"][0][0] = False
    elif constraint == "defect_limit":
        case.private["quality"]["defect_bps"][0][0] = 101
    elif constraint == "deadline":
        case.private["logistics"]["delivery_days"][0][0] = 9
    elif constraint == "capacity":
        case.private["operations"]["capacities"][0] = 0
    elif constraint == "lot_count":
        allocation[:3] = [0, 0, 0]
    elif constraint == "risk_limit":
        case.public["risk_limit"] = 20
    elif constraint == "budget":
        case.public["budget"] = 222
    expected = reference_values(case, allocation)
    actual = evaluate_submission(case, {"allocation": allocation})
    assert expected["violations"] == (constraint,)
    assert actual["format_valid"] and not actual["feasible"] and actual["score"] == 0
    assert actual["cost"] == expected["cost"] and actual["spend"] == expected["spend"]
    assert actual["risk"] == expected["risk"] and actual["regret"] is None and not actual["optimal"]
    failed = [check for check in actual["checks"] if not check["passed"]]
    assert len(failed) == 1 and failed[0]["id"].split(".")[0] == constraint
    assert failed[0]["source_fact_ids"] and failed[0]["reason"] and failed[0]["predicate"]


@pytest.mark.parametrize("submission", [None, {}, [], "{}", {"allocation": list(range(5))},
    {"allocation": list(range(7))}, {"allocation": tuple(range(6))}, {"allocation": [True, 1, 2, 3, 4, 5]},
    {"allocation": [0.0, 1, 2, 3, 4, 5]}, {"allocation": ["0", 1, 2, 3, 4, 5]},
    {"allocation": [-1, 1, 2, 3, 4, 5]}, {"allocation": [6, 1, 2, 3, 4, 5]},
    {"allocation": list(range(6)), "score": 100}, {"allocation": list(range(6)), "explanation": "trust me"}])
def test_model_invalid_or_missing_submission_is_zero_without_repair(submission):
    actual = evaluate_submission(hand_case(), submission)
    assert not actual["format_valid"] and not actual["feasible"] and not actual["optimal"]
    assert actual["score"] == 0 and actual["missing"] is (submission is None)
    assert all(actual[name] is None for name in ("cost", "spend", "risk", "regret"))
    assert actual["checks"][0]["reason"] and not actual["checks"][0]["passed"]


def test_case_and_projection_do_not_share_mutable_input_or_output_storage():
    original = hand_case(restricted=True)
    public, private = copy.deepcopy(original.public), copy.deepcopy(original.private)
    provenance = {"seed": "private-seed-canary", "oracle": {"Cstar": -123}}
    case = Case(public, private, provenance)
    public["quantities"][0] = 999
    private["finance"]["base_quotes"][0][0] = 999
    provenance["oracle"]["Cstar"] = 999
    assert case.public == original.public and case.private == original.private
    assert case.provenance["oracle"]["Cstar"] == -123
    view = role_view(case, "finance")
    view["public"]["quantities"][0] = 999
    view["public"]["requirements"]["certified"] = False
    view["facts"]["finance.base_quotes.lot-1.supplier-1"] = 999
    assert case.public == original.public and case.private == original.private
    assert role_view(case, "finance")["facts"] == reference_facts(original, "finance")
    assert "private-seed-canary" not in json.dumps(role_view(case, "finance"))


@pytest.mark.parametrize("role", ROLES)
def test_role_projection_excludes_other_roles_and_future_case_state(role):
    case = hand_case(restricted=True)
    prior = role_view(case, role)
    hidden = ROLES[(ROLES.index(role) + 1) % 4]
    fields = {"finance": "base_quotes", "logistics": "shipping_costs", "quality": "quality_costs", "operations": "disruption_costs"}
    case.private[hidden][fields[hidden]][0][0] += 123
    assert role_view(case, role) == prior
    case.private[role][fields[role]][0][0] += 456
    current = role_view(case, role, case_alias="second-case")
    assert current["facts"] == reference_facts(case, role) and current["facts"] != prior["facts"]
    assert current["case_id"] == "second-case" and prior["case_id"] == "current-case"
    assert all(identifier.startswith(role + ".") for identifier in current["facts"])
    assert role_view(hand_case(restricted=True), role) == prior


@pytest.mark.parametrize("role", ["all", "evaluator", "oracle", "finance.logistics", None])
def test_role_projection_rejects_cross_role_or_evaluator_probes(role):
    with pytest.raises(ValueError):
        role_view(hand_case(), role)


def test_supplied_oracle_is_bound_to_current_nested_case_inputs():
    first = discount_case()
    oracle = enumerate_oracle(first)
    submission = {"allocation": [0, 0, 2, 3, 4, 5]}
    second = discount_case()
    second.private["quality"]["quality_costs"][0][0] += 1
    with pytest.raises(ValueError, match="oracle"):
        evaluate_submission(second, submission, oracle=oracle)
    first.private["finance"]["base_quotes"][0][0] += 1
    with pytest.raises(ValueError, match="oracle"):
        evaluate_submission(first, submission, oracle=oracle)
    fresh = enumerate_oracle(first)
    assert fresh.case_hash != oracle.case_hash
    assert evaluate_submission(first, submission, oracle=fresh)["cost"] == 64


@pytest.mark.parametrize("operation", [enumerate_oracle, lambda c: evaluate_submission(c, {"allocation": list(range(6))}),
                                       lambda c: role_view(c, "finance")])
def test_mutated_malformed_private_inputs_are_revalidated(operation):
    case = hand_case()
    case.private["finance"]["base_quotes"][0][0] = True
    with pytest.raises(ValueError):
        operation(case)


def test_blocks_are_reproducible_unique_and_balanced_across_positions():
    blocks = [generate_block("reference-software-fixture", split="development", block_index=index) for index in range(2)]
    for block in blocks:
        assert len(block) == 6
        labels = [case.provenance["difficulty"] for case in block]
        assert labels.count("medium") == labels.count("hard") == 3
        payloads = [json.dumps({"public": case.public, "private": case.private}, sort_keys=True) for case in block]
        assert len(set(payloads)) == 6
        assert all(case.provenance["difficulty_calibrated"] is False for case in block)
    assert all({blocks[0][i].provenance["difficulty"], blocks[1][i].provenance["difficulty"]} == {"medium", "hard"}
               for i in range(6))
    repeated = generate_block("reference-software-fixture", split="development", block_index=0)
    assert repeated == blocks[0]


def test_1000_fixture_grid_agrees_with_independent_reference():
    report = audit_fixture_grid(per_split=250)
    assert report["fixtures"] == 1_000 and set(report["splits"]) == set(SPLITS)
    assert all(split["fixtures"] == 250 for split in report["splits"].values())
    print("\nPROCUREMENT_V2_REFERENCE_AUDIT=" + json.dumps(report, sort_keys=True))


def test_standalone_audit_refuses_disabled_assertions():
    script = Path(__file__).resolve().parents[1] / "scripts" / "validate_procurement_v2.py"
    result = subprocess.run([sys.executable, "-O", str(script), "--per-split", "1"], capture_output=True, text=True)
    assert result.returncode != 0
    assert "Verification requires Python assertions" in result.stderr
