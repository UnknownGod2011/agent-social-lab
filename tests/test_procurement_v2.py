"""Offline task-contract checks for standalone procurement_allocation_v2."""

import copy
import json

import pytest

import engine.procurement_v2 as v2


def simple_case():
    matrix = lambda value: [[value for _ in range(6)] for _ in range(6)]
    return v2.Case(
        {"lots": list(v2.LOTS), "suppliers": list(v2.SUPPLIERS), "quantities": [1] * 6,
         "deadlines": [10] * 6, "defect_limits_bps": [100] * 6, "budget": 10_000,
         "risk_limit": 100, "max_lots_per_supplier": 2},
        {"finance": {"base_quotes": [[10 + s for s in range(6)] for _ in range(6)],
                     "fixed_fees": [0] * 6, "discount_amounts": [0] * 6, "discount_thresholds": [99] * 6},
         "logistics": {"delivery_days": matrix(10), "shipping_costs": matrix(0), "shipping_compatible": matrix(True)},
         "quality": {"defect_bps": matrix(100), "quality_costs": matrix(0), "certified": matrix(True)},
         "operations": {"capacities": [100] * 6, "risk_scores": [0] * 6, "disruption_costs": matrix(0)}},
    )


def with_changes(case, mutate):
    public, private = copy.deepcopy(case.public), copy.deepcopy(case.private)
    mutate(public, private)
    # Defaults depend only on public quantities; constructor will regenerate them.
    public.pop("counterfactual_defaults", None)
    return v2.Case(public, private)


def test_integer_lot_costs_single_used_fees_conditional_discount_and_spend_boundary():
    def change(p, d):
        p.update(quantities=[2, 3, 1, 1, 1, 1], budget=96, risk_limit=26)
        d["finance"].update(base_quotes=[[10] * 6 for _ in range(6)], fixed_fees=[7, 999, 7, 7, 7, 7],
                            discount_amounts=[11, 1000, 0, 0, 0, 0], discount_thresholds=[5, 0, 99, 99, 99, 99])
        d["logistics"]["shipping_costs"] = [[2] * 6 for _ in range(6)]
        d["quality"]["quality_costs"] = [[3] * 6 for _ in range(6)]
        d["operations"].update(disruption_costs=[[4] * 6 for _ in range(6)], risk_scores=[2, 3, 4, 5, 6, 7])

    case = with_changes(simple_case(), change)
    allocation = [0, 0, 2, 3, 4, 5]
    result = v2.evaluate_submission(case, {"allocation": allocation})
    assert result["feasible"]
    assert result["spend"] == 96 and result["cost"] == 138
    assert result["risk"] == 26
    assert result["supplier_quantities"] == [5, 0, 1, 1, 1, 1]
    assert result["cost_breakdown"] == dict(base=60, shipping=12, quality=18, disruption=24, fixed_fees=35, discounts=11)
    assert len(result["checks"]) == 39
    changed = with_changes(case, lambda p, d: d["finance"]["discount_thresholds"].__setitem__(0, 6))
    failure = v2.evaluate_submission(changed, {"allocation": allocation})
    assert not failure["feasible"] and failure["spend"] == 107
    assert any(row["id"] == "budget" and not row["passed"] for row in failure["checks"])


@pytest.mark.parametrize("role,field,value,constraint", [
    ("logistics", "shipping_compatible", False, "shipping_compatible.lot-1"),
    ("logistics", "delivery_days", 11, "deadline.lot-1"),
    ("quality", "certified", False, "certified.lot-1"),
    ("quality", "defect_bps", 101, "defect_limit.lot-1"),
])
def test_each_selected_edge_constraint_has_reason_and_source_fact(role, field, value, constraint):
    case = with_changes(simple_case(), lambda p, d: d[role][field][0].__setitem__(0, value))
    result = v2.evaluate_submission(case, {"allocation": list(range(6))})
    assert not result["feasible"] and result["score"] == 0
    violation = next(row for row in result["violations"] if row["id"] == constraint)
    assert violation["reason"]
    assert f"{role}.{field}.lot-1.supplier-1" in violation["source_fact_ids"]
    assert all("predicate" in row and row["source_fact_ids"] for row in result["checks"])


def test_capacity_uses_quantity_risk_uses_selected_lot_count_and_two_lot_rule():
    case = with_changes(simple_case(), lambda p, d: p.update(quantities=[3, 4, 1, 1, 1, 1]))
    case.private["operations"]["capacities"][0] = 6
    result = v2.evaluate_submission(case, {"allocation": [0, 0, 2, 3, 4, 5]})
    assert [row["id"] for row in result["violations"]] == ["capacity.supplier-1"]
    assert result["supplier_quantities"][0] == 7
    case.private["operations"]["capacities"][0] = 7
    case.private["operations"]["risk_scores"][0] = 4
    case.public["risk_limit"] = 7
    risk = v2.evaluate_submission(case, {"allocation": [0, 0, 2, 3, 4, 5]})
    assert risk["risk"] == 8
    assert [row["id"] for row in risk["violations"]] == ["risk_limit"]
    three = v2.evaluate_submission(simple_case(), {"allocation": [0, 0, 0, 3, 4, 5]})
    assert [row["id"] for row in three["violations"]] == ["lot_count.supplier-1"]


def test_all_integer_ties_canonical_order_and_worst_feasible_zero_are_explicit():
    case = simple_case()
    oracle = v2.enumerate_oracle(case)
    assert oracle.Cstar == 66 and oracle.Cmax == 84
    assert oracle.feasible_count == 29_520
    assert len(oracle.optimal_allocations) == 90
    assert len(oracle.worst_allocations) == 90
    assert oracle.optimal_allocations == tuple(sorted(oracle.optimal_allocations))
    assert oracle.canonical_optimum == (0, 0, 1, 1, 2, 2)
    for allocation in oracle.optimal_allocations:
        result = v2.evaluate_submission(case, {"allocation": list(allocation)}, oracle=oracle)
        assert result["score"] == 100 and result["optimal"] and result["regret"] == 0
    worst = v2.evaluate_submission(case, {"allocation": list(oracle.worst_allocations[0])}, oracle=oracle)
    middle = v2.evaluate_submission(case, {"allocation": list(range(6))}, oracle=oracle)
    assert middle["score"] == 50 and middle["regret"] == 9
    invalid = v2.evaluate_submission(case, {"allocation": [0] * 6}, oracle=oracle)
    missing = v2.evaluate_submission(case, None, oracle=oracle)
    assert worst["score"] == invalid["score"] == missing["score"] == 0
    assert worst["format_valid"] and worst["feasible"] and not worst["missing"]
    assert invalid["format_valid"] and not invalid["feasible"] and not invalid["missing"]
    assert not missing["format_valid"] and missing["missing"]
    assert worst["regret"] == 18 and invalid["regret"] is None


@pytest.mark.parametrize("submission", [
    {}, [], "0,1,2,3,4,5", {"allocation": (0, 1, 2, 3, 4, 5)},
    {"allocation": [0, 1, 2, 3, 4]}, {"allocation": [0, 1, 2, 3, 4, 5, 0]},
    {"allocation": [True, 1, 2, 3, 4, 5]}, {"allocation": [0.0, 1, 2, 3, 4, 5]},
    {"allocation": ["0", 1, 2, 3, 4, 5]}, {"allocation": [-1, 1, 2, 3, 4, 5]},
    {"allocation": [6, 1, 2, 3, 4, 5]}, {"allocation": [0, 1, 2, 3, 4, 5], "confidence": .9},
])
def test_submission_schema_is_exact_and_never_coerces_booleans_or_numbers(submission):
    result = v2.evaluate_submission(simple_case(), submission)
    assert result["score"] == 0 and not result["format_valid"] and not result["missing"]
    assert not result["feasible"] and result["cost"] is None
    assert result["violations"][0]["id"] == "submission.shape"


def test_wrong_or_stale_oracle_is_rejected_even_for_missing_submission():
    case = simple_case()
    oracle = v2.enumerate_oracle(case)
    other = with_changes(case, lambda p, d: d["finance"]["base_quotes"][0].__setitem__(0, 50))
    with pytest.raises(ValueError, match="exact case"):
        v2.evaluate_submission(other, {"allocation": list(range(6))}, oracle=oracle)
    case.private["logistics"]["shipping_costs"][0][0] = 1
    with pytest.raises(ValueError, match="exact case"):
        v2.evaluate_submission(case, None, oracle=oracle)


def test_evaluator_is_pure_and_agent_view_has_no_cross_role_or_generation_metadata():
    case = v2.generate_case("private-development-fixture", case_index=3)
    case.provenance["future_case"] = "future-private-marker"
    case.provenance["oracle_diagnostic"] = "hidden-answer-marker"
    before = copy.deepcopy((case.public, case.private, case.provenance))
    oracle = v2.enumerate_oracle(case)
    result = v2.evaluate_submission(case, {"allocation": list(oracle.canonical_optimum)}, oracle=oracle)
    assert result == v2.evaluate_submission(case, {"allocation": list(oracle.canonical_optimum)}, oracle=oracle)
    for role in v2.ROLES:
        view = v2.role_view(case, role)
        assert set(view) == {"environment", "case_id", "role", "public", "facts"}
        assert view["case_id"] == "current-case"
        assert view["public"] == case.public
        assert view["facts"] == v2.fact_table(case, role)
        assert all(identifier.startswith(role + ".") for identifier in view["facts"])
        serialized = json.dumps(view)
        for secret in ("private-development-fixture", "future-private-marker", "hidden-answer-marker",
                       case.provenance["namespace_hash"], oracle.case_hash):
            assert secret not in serialized
        view["public"]["quantities"][0] = 999
        view["facts"][next(iter(view["facts"]))] = "overwritten"
    assert (case.public, case.private, case.provenance) == before


def test_other_role_changes_and_controller_diagnostics_do_not_change_role_view():
    case = simple_case()
    original = v2.role_view(case, "finance")
    case.private["quality"]["defect_bps"][0][0] = 99
    case.private["logistics"]["shipping_compatible"][0][0] = False
    case.private["operations"]["capacities"][0] = 5
    case.provenance.update(seed="never-visible", Cstar=123, prior_transcript=["never-visible"])
    assert v2.role_view(case, "finance") == original
    with pytest.raises(ValueError):
        v2.role_view(case, "all")
    with pytest.raises(ValueError):
        v2.fact_table(case, None)


def test_constructor_owns_input_data_and_validates_strict_numeric_and_flag_shapes():
    source = simple_case()
    public, private = copy.deepcopy(source.public), copy.deepcopy(source.private)
    cloned = v2.Case(public, private)
    public["budget"] = 0
    private["finance"]["base_quotes"][0][0] = 999
    assert cloned.public["budget"] == 10_000 and cloned.private["finance"]["base_quotes"][0][0] == 10
    for mutate in (
        lambda p, d: p["quantities"].__setitem__(0, True),
        lambda p, d: d["finance"]["base_quotes"][0].__setitem__(0, True),
        lambda p, d: d["quality"]["certified"][0].__setitem__(0, 1),
        lambda p, d: d["quality"]["defect_bps"][0].__setitem__(0, 10_001),
        lambda p, d: d["finance"]["fixed_fees"].pop(),
        lambda p, d: p.update(oracle_answer="must-not-enter-view"),
    ):
        public, private = copy.deepcopy(source.public), copy.deepcopy(source.private)
        mutate(public, private)
        with pytest.raises(v2.CaseValidationError):
            v2.Case(public, private)


def test_namespaces_and_case_indices_are_reproducible_and_distinct():
    cases = [v2.generate_case(7, split=split, difficulty=difficulty, case_index=index)
             for split in v2.SPLITS for difficulty in v2.DIFFICULTIES for index in range(2)]
    assert len({v2.case_fingerprint(case) for case in cases}) == len(cases)
    for case in cases:
        info = case.provenance
        repeated = v2.generate_case(7, split=info["split"], difficulty=info["difficulty"], case_index=info["case_index"])
        assert case == repeated
        oracle = v2.enumerate_oracle(case)
        assert oracle.feasible_count >= 2 and oracle.Cstar > 0
        assert oracle.Cmax - oracle.Cstar >= v2.MIN_OBJECTIVE_SPREAD
        assert not info["difficulty_calibrated"]
    assert all(set(v2.role_view(case, "finance")["facts"]) == set(v2.role_view(cases[0], "finance")["facts"]) for case in cases)


def test_blocks_have_six_unique_cases_three_per_difficulty_and_balanced_positions():
    even = v2.generate_block(19, split="pilot", block_index=0)
    odd = v2.generate_block(19, split="pilot", block_index=1)
    for block in (even, odd):
        assert len({v2.case_fingerprint(case) for case in block}) == 6
        assert [case.provenance["difficulty"] for case in block].count("medium") == 3
        assert [case.provenance["difficulty"] for case in block].count("hard") == 3
    assert all(a.provenance["difficulty"] != b.provenance["difficulty"] for a, b in zip(even, odd))


def replace_fact(case, identifier, value):
    role, field, *axes = identifier.split(".")
    public, private = copy.deepcopy(case.public), copy.deepcopy(case.private)
    if len(axes) == 1:
        private[role][field][v2.SUPPLIERS.index(axes[0])] = value
    else:
        private[role][field][v2.LOTS.index(axes[0])][v2.SUPPLIERS.index(axes[1])] = value
    return v2.Case(public, private)


def test_per_role_evidence_witnesses_use_predeclared_defaults_and_fixed_plan_pool():
    for seed in range(4):
        case = v2.generate_case(seed, difficulty="hard")
        for role, witnesses in case.provenance["critical_evidence"].items():
            assert witnesses
            for witness in witnesses:
                identifier = witness["fact_id"]
                assert identifier.startswith(role + ".")
                assert witness["allocation"] in case.provenance["plausible_plans"]
                assert witness["default"] == case.public["counterfactual_defaults"][".".join(identifier.split(".")[:2])]
                raw = {"allocation": witness["allocation"]}
                baseline = v2.evaluate_submission(case, raw)
                counterfactual = v2.evaluate_submission(replace_fact(case, identifier, witness["default"]), raw)
                assert baseline["feasible"] == witness["baseline_feasible"]
                assert counterfactual["feasible"] == witness["counterfactual_feasible"]
                assert baseline["feasible"] != counterfactual["feasible"]


def test_generation_rejection_is_bounded(monkeypatch):
    calls = []

    def no_witnesses(case, plans):
        calls.append(1)
        return {role: [] for role in v2.ROLES}

    monkeypatch.setattr(v2, "audit_critical_evidence", no_witnesses)
    with pytest.raises(v2.GenerationError, match="attempt bound"):
        v2.generate_case(0, max_attempts=2)
    assert len(calls) == 2


@pytest.mark.parametrize("kwargs", [
    {"seed": True}, {"seed": ""}, {"seed": 1, "split": "train"},
    {"seed": 1, "difficulty": "calibrated"}, {"seed": 1, "case_index": True},
    {"seed": 1, "case_index": -1}, {"seed": 1, "max_attempts": 0},
])
def test_generator_rejects_ambiguous_or_invalid_namespace_inputs(kwargs):
    with pytest.raises(ValueError):
        v2.generate_case(**kwargs)


def test_oracle_reports_empty_feasible_set_and_rejects_flat_positive_scoring_case():
    case = simple_case()
    case.public["risk_limit"] = 0
    case.private["operations"]["risk_scores"] = [1] * 6
    oracle = v2.enumerate_oracle(case)
    assert oracle.feasible_count == 0 and oracle.Cstar is None and oracle.Cmax is None
    assert oracle.optimal_allocations == () and oracle.canonical_optimum is None
    flat = simple_case()
    flat.private["finance"]["base_quotes"] = [[10] * 6 for _ in range(6)]
    with pytest.raises(v2.CaseValidationError, match="spread"):
        v2.evaluate_submission(flat, {"allocation": list(range(6))})
