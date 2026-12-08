"""Independent exact reference and aggregate-only procurement v2 fixture audit.

The reference mathematics below does not call production scoring, constraint, or
enumeration helpers. The CLI compares their results using the same case inputs.
It makes no model calls and prints no private casebooks.
"""
from __future__ import annotations

import argparse
from collections import Counter
import copy
from dataclasses import dataclass
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SPLITS = ("development", "pilot", "confirmatory", "external")
ROLES = ("finance", "logistics", "quality", "operations")


@dataclass(frozen=True)
class ReferenceOracle:
    minimum: int
    maximum: int
    feasible_count: int
    optima: tuple[tuple[int, ...], ...]
    worst: tuple[tuple[int, ...], ...]
    samples: tuple[tuple[int, ...], ...]


def reference_values(case, allocation):
    """Evaluate the charter's integer arithmetic and hard predicates directly."""
    if (not isinstance(allocation, (list, tuple)) or len(allocation) != 6
            or any(type(supplier) is not int or not 0 <= supplier < 6 for supplier in allocation)):
        return dict(feasible=False, cost=None, spend=None, risk=None, violations=("format",))
    public = case.public
    finance, logistics, quality, operations = (case.private[role] for role in ROLES)
    quantities = [0] * 6
    counts = [0] * 6
    spend = penalty = risk = 0
    violations = []
    for lot, supplier in enumerate(allocation):
        quantities[supplier] += public["quantities"][lot]
        counts[supplier] += 1
        spend += finance["base_quotes"][lot][supplier] + logistics["shipping_costs"][lot][supplier]
        penalty += quality["quality_costs"][lot][supplier] + operations["disruption_costs"][lot][supplier]
        risk += operations["risk_scores"][supplier]
        if not logistics["shipping_compatible"][lot][supplier]:
            violations.append("shipping_compatible")
        if not quality["certified"][lot][supplier]:
            violations.append("certified")
        if quality["defect_bps"][lot][supplier] > public["defect_limits_bps"][lot]:
            violations.append("defect_limit")
        if logistics["delivery_days"][lot][supplier] > public["deadlines"][lot]:
            violations.append("deadline")
    for supplier in range(6):
        if quantities[supplier] > operations["capacities"][supplier]:
            violations.append("capacity")
        if counts[supplier] > public["max_lots_per_supplier"]:
            violations.append("lot_count")
        if counts[supplier]:
            spend += finance["fixed_fees"][supplier]
            if quantities[supplier] >= finance["discount_thresholds"][supplier]:
                spend -= finance["discount_amounts"][supplier]
    if risk > public["risk_limit"]:
        violations.append("risk_limit")
    if spend > public["budget"]:
        violations.append("budget")
    return dict(feasible=not violations, cost=spend + penalty, spend=spend, risk=risk,
                violations=tuple(violations))


def reference_oracle(case):
    """Enumerate every feasible prefix; budget is checked only at complete plans.

    A later quantity discount can make a costly prefix affordable. The pruning
    below uses only edge restrictions and monotone count, capacity, and risk.
    """
    public = case.public
    finance, logistics, quality, operations = (case.private[role] for role in ROLES)
    allowed = [tuple(s for s in range(6)
                     if logistics["shipping_compatible"][i][s] and quality["certified"][i][s]
                     and logistics["delivery_days"][i][s] <= public["deadlines"][i]
                     and quality["defect_bps"][i][s] <= public["defect_limits_bps"][i])
               for i in range(6)]
    quantities = [0] * 6
    counts = [0] * 6
    plan = [0] * 6
    count = 0
    minimum = maximum = None
    optima, worst = [], []
    one_per_cost = {}

    def visit(lot, monetary, penalty, risk):
        nonlocal count, minimum, maximum, optima, worst
        if lot == 6:
            spend = monetary + sum(finance["fixed_fees"][s] - (
                finance["discount_amounts"][s] if quantities[s] >= finance["discount_thresholds"][s] else 0)
                for s in range(6) if counts[s])
            if spend > public["budget"]:
                return
            cost = spend + penalty
            allocation = tuple(plan)
            count += 1
            one_per_cost.setdefault(cost, allocation)
            if minimum is None or cost < minimum:
                minimum, optima = cost, [allocation]
            elif cost == minimum:
                optima.append(allocation)
            if maximum is None or cost > maximum:
                maximum, worst = cost, [allocation]
            elif cost == maximum:
                worst.append(allocation)
            return
        for supplier in allowed[lot]:
            updated_load = quantities[supplier] + public["quantities"][lot]
            updated_risk = risk + operations["risk_scores"][supplier]
            if (counts[supplier] >= public["max_lots_per_supplier"]
                    or updated_load > operations["capacities"][supplier] or updated_risk > public["risk_limit"]):
                continue
            quantities[supplier] = updated_load
            counts[supplier] += 1
            plan[lot] = supplier
            visit(lot + 1,
                  monetary + finance["base_quotes"][lot][supplier] + logistics["shipping_costs"][lot][supplier],
                  penalty + quality["quality_costs"][lot][supplier] + operations["disruption_costs"][lot][supplier],
                  updated_risk)
            counts[supplier] -= 1
            quantities[supplier] -= public["quantities"][lot]

    visit(0, 0, 0, 0)
    if not count:
        raise ValueError("Reference found no feasible allocation")
    ordered_costs = sorted(one_per_cost)
    samples = tuple(dict.fromkeys((min(optima), min(worst), one_per_cost[ordered_costs[len(ordered_costs) // 2]])))
    return ReferenceOracle(minimum, maximum, count, tuple(sorted(optima)), tuple(sorted(worst)), samples)


def reference_facts(case, role):
    """Construct role-owned semantic IDs independently from the projection code."""
    result = {}
    for field, values in case.private[role].items():
        if isinstance(values[0], list):
            for lot, row in zip(case.public["lots"], values):
                for supplier, value in zip(case.public["suppliers"], row):
                    result[f"{role}.{field}.{lot}.{supplier}"] = value
        else:
            for supplier, value in zip(case.public["suppliers"], values):
                result[f"{role}.{field}.{supplier}"] = value
    return result


def verify_witnesses(case):
    """Recompute each declared counterfactual using independent feasibility math."""
    plans = {tuple(plan) for plan in case.provenance["plausible_plans"]}
    witnesses = case.provenance["critical_evidence"]
    fields = Counter()
    for role in ROLES:
        assert witnesses[role], f"No relevance witness for {role}"
        for witness in witnesses[role]:
            allocation = tuple(witness["allocation"])
            assert allocation in plans, "Witness was selected outside the declared plausible-plan pool"
            fact_id = witness["fact_id"]
            parts = fact_id.split(".")
            assert parts[0] == role and fact_id in reference_facts(case, role)
            field_path = ".".join(parts[:2])
            assert witness["default"] == case.public["counterfactual_defaults"][field_path]
            altered = copy.deepcopy(case.private)
            if len(parts) == 4:
                lot = case.public["lots"].index(parts[2])
                supplier = case.public["suppliers"].index(parts[3])
                altered[role][parts[1]][lot][supplier] = witness["default"]
            else:
                assert len(parts) == 3
                supplier = case.public["suppliers"].index(parts[2])
                altered[role][parts[1]][supplier] = witness["default"]
            baseline = reference_values(case, allocation)["feasible"]
            counterfactual = reference_values(SimpleNamespace(public=case.public, private=altered), allocation)["feasible"]
            assert baseline == witness["baseline_feasible"]
            assert counterfactual == witness["counterfactual_feasible"]
            assert baseline != counterfactual, f"Unverified critical evidence: {fact_id}"
            fields[field_path] += 1
    return fields


def audit_fixture_grid(per_split=250, *, seed_start=0, splits=SPLITS):
    if not __debug__:
        raise RuntimeError("Verification requires Python assertions; run the audit without -O or -OO.")
    from engine.procurement_v2 import enumerate_oracle, evaluate_submission, generate_case, role_view

    reports = {}
    hashes = set()
    combined = hashlib.sha256()
    for split in splits:
        counts, spreads, attempts, ties, scores = [], [], [], 0, 0
        evidence_fields = Counter()
        supplier_counts = Counter()
        for offset in range(per_split):
            seed = seed_start + offset
            difficulty = "medium" if offset % 2 == 0 else "hard"
            case = generate_case(seed, split=split, difficulty=difficulty, case_index=0)
            reference = reference_oracle(case)
            oracle = enumerate_oracle(case)
            context = (split, seed, difficulty)
            assert oracle.Cstar == reference.minimum, context
            assert oracle.Cmax == reference.maximum, context
            assert oracle.feasible_count == reference.feasible_count, context
            assert tuple(sorted(oracle.optimal_allocations)) == reference.optima, context
            assert tuple(sorted(oracle.worst_allocations)) == reference.worst, context
            assert tuple(oracle.canonical_optimum) == reference.optima[0], context
            assert reference.feasible_count >= 2 and 0 < reference.minimum < reference.maximum, context
            for allocation in reference.samples:
                expected = reference_values(case, allocation)
                actual = evaluate_submission(case, {"allocation": list(allocation)}, oracle=oracle)
                score = Fraction(100 * (reference.maximum - expected["cost"]), reference.maximum - reference.minimum)
                assert actual["format_valid"] and actual["feasible"] and not actual["missing"], context
                assert (actual["cost"], actual["spend"], actual["risk"]) == (
                    expected["cost"], expected["spend"], expected["risk"]), context
                assert abs(actual["score"] - float(score)) <= 1e-10, context
                assert actual["regret"] == expected["cost"] - reference.minimum, context
                assert actual["optimal"] == (expected["cost"] == reference.minimum), context
                scores += 1
            evidence_fields.update(verify_witnesses(case))
            for role in ROLES:
                view = role_view(case, role)
                assert set(view) == {"environment", "case_id", "role", "public", "facts"}, context
                assert view["environment"] == "procurement_allocation_v2" and view["case_id"] == "current-case", context
                assert view["role"] == role and view["public"] == case.public, context
                assert view["facts"] == reference_facts(case, role), context
                assert not {"seed", "split", "difficulty", "case_index", "provenance", "case_hash", "oracle",
                            "Cstar", "Cmax", "optimal_allocations", "critical_evidence", "plausible_plans"}.intersection(view["public"]), context
            serialized = json.dumps({"public": case.public, "private": case.private}, sort_keys=True, separators=(",", ":"))
            digest = hashlib.sha256(serialized.encode()).hexdigest()
            assert digest not in hashes, "Repeated scenario across seed/split fixture grid"
            hashes.add(digest)
            combined.update(f"{split}:{seed}:{difficulty}:{digest}\n".encode())
            counts.append(reference.feasible_count)
            spreads.append(reference.maximum - reference.minimum)
            attempts.append(case.provenance["generation_attempt"])
            ties += len(reference.optima) > 1
            supplier_counts.update(reference.optima[0])
        reports[split] = {
            "fixtures": per_split, "score_comparisons": scores,
            "feasible_count_min": min(counts), "feasible_count_max": max(counts),
            "objective_spread_min": min(spreads), "objective_spread_max": max(spreads),
            "generation_attempt_max": max(attempts), "generation_attempt_mean": sum(attempts) / len(attempts),
            "cases_with_tied_optima": ties,
            "canonical_optimum_supplier_counts": {str(k): supplier_counts[k] for k in range(6)},
            "verified_critical_fields": dict(sorted(evidence_fields.items())),
        }
    return {
        "audit_version": 1, "environment": "procurement_allocation_v2",
        "fixtures": len(hashes), "seed_start": seed_start, "per_split": per_split,
        "fixture_digest_sha256": combined.hexdigest(), "splits": reports,
        "data_status": "Development-only software fixtures in all four namespace labels; not pilot, confirmatory, or external benchmark study data.",
        "future_study_seeds": "Actual studies require fresh private high-entropy seeds; never reuse these public audit seeds.",
        "scope": "Exact scoring, constraints, tied extrema, declared relevance witnesses and role projection only; no calibrated-difficulty or novelty claim.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--per-split", type=int, default=250)
    parser.add_argument("--seed-start", type=int, default=0)
    args = parser.parse_args()
    if args.per_split < 1 or args.seed_start < 0:
        parser.error("per-split must be positive and seed-start nonnegative")
    print(json.dumps(audit_fixture_grid(args.per_split, seed_start=args.seed_start), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
