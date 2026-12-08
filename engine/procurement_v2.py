"""Standalone procurement_allocation_v2 task, generator, and exact evaluator.

This module is deliberately not connected to the v1 API, scheduler, or studies.
Case/provenance/oracle objects are controller-only. Only role_view() is suitable
for an agent context. Prototype difficulty labels are not empirically calibrated.
"""

from __future__ import annotations

import copy
import hashlib
import json
import random
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any

ENVIRONMENT = "procurement_allocation_v2"
GENERATOR_VERSION = "procurement_allocation_v2.generator.1"
LOTS = tuple(f"lot-{i}" for i in range(1, 7))
SUPPLIERS = tuple(f"supplier-{i}" for i in range(1, 7))
ROLES = ("finance", "logistics", "quality", "operations")
SPLITS = ("development", "pilot", "confirmatory", "external")
DIFFICULTIES = ("medium", "hard")
MIN_OBJECTIVE_SPREAD = 50
OBJECTIVE = ("Minimize lot-level base + shipping + quality + disruption costs, plus one fixed fee "
             "per used supplier, minus one discount per used supplier meeting its quantity threshold.")
FIELDS = {
    "finance": {"base_quotes": "matrix", "fixed_fees": "vector", "discount_amounts": "vector",
                "discount_thresholds": "vector"},
    "logistics": {"delivery_days": "matrix", "shipping_costs": "matrix", "shipping_compatible": "flags"},
    "quality": {"defect_bps": "matrix", "quality_costs": "matrix", "certified": "flags"},
    "operations": {"capacities": "vector", "risk_scores": "vector", "disruption_costs": "matrix"},
}
_PUBLIC_REQUIRED = {"lots", "suppliers", "quantities", "deadlines", "defect_limits_bps", "budget",
                    "risk_limit", "max_lots_per_supplier"}
_PUBLIC_CONSTANTS = {"objective", "requirements", "cost_units", "risk_units", "counterfactual_defaults"}


class CaseValidationError(ValueError):
    """Malformed task data; never a model-generated submission failure."""


class GenerationError(RuntimeError):
    """Bounded generator could not satisfy its declared offline acceptance rules."""


def _integer(value: Any, minimum: int = 0, maximum: int | None = None) -> bool:
    return type(value) is int and value >= minimum and (maximum is None or value <= maximum)


def _defaults(quantities) -> dict[str, int | bool]:
    result = {f"{role}.{name}": (True if kind == "flags" else 0)
              for role, names in FIELDS.items() for name, kind in names.items()}
    result["operations.capacities"] = sum(quantities)
    result["finance.discount_thresholds"] = sum(quantities) + 1
    return result


def _validate(public: dict, private: dict) -> None:
    if type(public) is not dict or not _PUBLIC_REQUIRED <= public.keys() or public.keys() - _PUBLIC_REQUIRED - _PUBLIC_CONSTANTS:
        raise CaseValidationError("Public case fields do not match the v2 schema.")
    if public["lots"] != list(LOTS) or public["suppliers"] != list(SUPPLIERS):
        raise CaseValidationError("A v2 case has six fixed neutral lot and supplier identifiers.")
    for name in ("quantities", "deadlines", "defect_limits_bps"):
        values = public[name]
        if (type(values) is not list or len(values) != 6
                or any(not _integer(value, 1 if name == "quantities" else 0,
                                    10_000 if name == "defect_limits_bps" else None) for value in values)):
            raise CaseValidationError("Public quantity, day, or basis-point vector is invalid.")
    if any(not _integer(public[name]) for name in ("budget", "risk_limit")):
        raise CaseValidationError("Budget and risk ceiling must be nonnegative integers.")
    if type(public["max_lots_per_supplier"]) is not int or public["max_lots_per_supplier"] != 2:
        raise CaseValidationError("The v2 public supplier lot limit is exactly two.")
    expected_constants = {
        "objective": OBJECTIVE, "requirements": {"shipping_compatible": True, "certified": True},
        "cost_units": "integer lot-level monetary units", "risk_units": "integer risk points per selected lot",
        "counterfactual_defaults": _defaults(public["quantities"]),
    }
    for name, expected in expected_constants.items():
        if name in public and public[name] != expected:
            raise CaseValidationError("Public task definitions must use the v2 constants.")
    if type(private) is not dict or set(private) != set(ROLES):
        raise CaseValidationError("Exactly four role-private dictionaries are required.")
    for role, names in FIELDS.items():
        if type(private[role]) is not dict or set(private[role]) != set(names):
            raise CaseValidationError("Private fact fields do not match the role schema.")
        for name, kind in names.items():
            values = private[role][name]
            if type(values) is not list or len(values) != 6:
                raise CaseValidationError("Private fact arrays must have six entries per axis.")
            if kind != "vector":
                if any(type(row) is not list or len(row) != 6 for row in values):
                    raise CaseValidationError("Private fact matrices must be six by six.")
                cells = [value for row in values for value in row]
            else:
                cells = values
            if kind == "flags":
                valid = all(type(value) is bool for value in cells)
            else:
                valid = all(_integer(value, maximum=10_000 if name == "defect_bps" else None) for value in cells)
            if not valid:
                raise CaseValidationError("Private amounts must be nonnegative integers and flags must be booleans.")


@dataclass(frozen=True)
class Case:
    """Validated owned snapshot. Nested dictionaries are revalidated by evaluators."""
    public: dict[str, Any]
    private: dict[str, dict[str, Any]] = field(repr=False)
    provenance: dict[str, Any] = field(default_factory=dict, repr=False)

    def __post_init__(self):
        public, private = copy.deepcopy(self.public), copy.deepcopy(self.private)
        _validate(public, private)
        public.update({
            "objective": OBJECTIVE, "requirements": {"shipping_compatible": True, "certified": True},
            "cost_units": "integer lot-level monetary units", "risk_units": "integer risk points per selected lot",
            "counterfactual_defaults": _defaults(public["quantities"]),
        })
        if type(self.provenance) is not dict:
            raise CaseValidationError("Controller provenance must be a dictionary.")
        object.__setattr__(self, "public", public)
        object.__setattr__(self, "private", private)
        object.__setattr__(self, "provenance", copy.deepcopy(self.provenance))


@dataclass(frozen=True)
class Oracle:
    case_hash: str
    feasible_count: int
    Cstar: int | None
    Cmax: int | None
    optimal_allocations: tuple[tuple[int, ...], ...]
    worst_allocations: tuple[tuple[int, ...], ...]
    canonical_optimum: tuple[int, ...] | None


def case_fingerprint(case: Case) -> str:
    _validate(case.public, case.private)
    payload = {"environment": ENVIRONMENT, "public": case.public, "private": case.private}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _fact_id(role: str, name: str, supplier: int, lot: int | None = None) -> str:
    middle = f".{LOTS[lot]}" if lot is not None else ""
    return f"{role}.{name}{middle}.{SUPPLIERS[supplier]}"


def fact_table(case: Case, role: str) -> dict[str, int | bool]:
    """Controller helper; role is mandatory so accidental all-role disclosure fails."""
    _validate(case.public, case.private)
    if role not in ROLES:
        raise ValueError("Unknown v2 role.")
    facts = {}
    for name, kind in FIELDS[role].items():
        values = case.private[role][name]
        if kind == "vector":
            facts.update({_fact_id(role, name, supplier): value for supplier, value in enumerate(values)})
        else:
            facts.update({_fact_id(role, name, supplier, lot): value
                          for lot, row in enumerate(values) for supplier, value in enumerate(row)})
    return facts


def role_view(case: Case, role: str, case_alias: str = "current-case") -> dict[str, Any]:
    """Only public fields and this role's facts; no hashes, seeds, oracle, or cache."""
    if type(case_alias) is not str or not case_alias or len(case_alias) > 128:
        raise ValueError("An opaque nonempty case alias is required.")
    return {"environment": ENVIRONMENT, "case_id": case_alias, "role": role,
            "public": copy.deepcopy(case.public), "facts": copy.deepcopy(fact_table(case, role))}


def _allocation_valid(allocation: Any) -> bool:
    return type(allocation) in (list, tuple) and len(allocation) == 6 and all(_integer(s, 0, 5) for s in allocation)


def _assess(case: Case, allocation, overrides: dict[str, Any] | None = None) -> dict[str, Any]:
    """Complete constraint ledger for a structurally valid allocation."""
    public, private = case.public, case.private
    overrides = overrides or {}
    checks = []
    breakdown = dict(base=0, shipping=0, quality=0, disruption=0, fixed_fees=0, discounts=0)
    quantities, counts = [0] * 6, [0] * 6
    money_ids, cost_ids, risk_ids = [], [], []
    risk = 0

    def read(role, name, supplier, lot=None):
        identifier = _fact_id(role, name, supplier, lot)
        value = private[role][name][supplier] if lot is None else private[role][name][lot][supplier]
        return overrides.get(identifier, value), identifier

    def check(identifier, passed, actual, limit, sources, reason, predicate):
        checks.append({"id": identifier, "passed": bool(passed), "actual": actual, "limit": limit,
                       "predicate": predicate, "source_fact_ids": sorted(set(sources)),
                       "reason": None if passed else reason})

    check("allocation.exactly_one_supplier_per_lot", True, 6, 6,
          ["public.lots", "public.suppliers"], "Each lot requires one valid supplier.", "one valid supplier for each lot")
    for lot, supplier in enumerate(allocation):
        quantity_id = f"public.quantities.{LOTS[lot]}"
        quantities[supplier] += public["quantities"][lot]
        counts[supplier] += 1
        values = {}
        ids = {}
        for role, name, component in (("finance", "base_quotes", "base"), ("logistics", "shipping_costs", "shipping"),
                                      ("quality", "quality_costs", "quality"), ("operations", "disruption_costs", "disruption")):
            value, identifier = read(role, name, supplier, lot)
            breakdown[component] += value
            cost_ids.append(identifier)
            if component in {"base", "shipping"}:
                money_ids.append(identifier)
        for role, name in (("logistics", "shipping_compatible"), ("logistics", "delivery_days"),
                           ("quality", "certified"), ("quality", "defect_bps")):
            values[name], ids[name] = read(role, name, supplier, lot)
        check(f"shipping_compatible.{LOTS[lot]}", values["shipping_compatible"], values["shipping_compatible"], True,
              [ids["shipping_compatible"], "public.requirements.shipping_compatible"],
              "Selected shipment is incompatible.", "shipping compatibility is true")
        check(f"certified.{LOTS[lot]}", values["certified"], values["certified"], True,
              [ids["certified"], "public.requirements.certified"],
              "Selected supplier lacks required certification.", "certification is true")
        check(f"defect_limit.{LOTS[lot]}", values["defect_bps"] <= public["defect_limits_bps"][lot],
              values["defect_bps"], public["defect_limits_bps"][lot],
              [ids["defect_bps"], f"public.defect_limits_bps.{LOTS[lot]}"],
              "Selected defect rate exceeds the lot limit.", "defect basis points <= lot limit")
        check(f"deadline.{LOTS[lot]}", values["delivery_days"] <= public["deadlines"][lot],
              values["delivery_days"], public["deadlines"][lot],
              [ids["delivery_days"], f"public.deadlines.{LOTS[lot]}"],
              "Selected delivery arrives after the lot deadline.", "delivery day <= deadline")
        points, identifier = read("operations", "risk_scores", supplier)
        risk += points
        risk_ids.append(identifier)

    for supplier in range(6):
        quantity_ids = [f"public.quantities.{LOTS[i]}" for i, selected in enumerate(allocation) if selected == supplier]
        capacity, capacity_id = read("operations", "capacities", supplier)
        check(f"capacity.{SUPPLIERS[supplier]}", quantities[supplier] <= capacity, quantities[supplier], capacity,
              [capacity_id, *quantity_ids], "Allocated quantity exceeds supplier capacity.", "allocated quantity <= capacity")
        check(f"lot_count.{SUPPLIERS[supplier]}", counts[supplier] <= 2, counts[supplier], 2,
              ["public.max_lots_per_supplier", "public.lots"], "Supplier serves more than two lots.", "lot count <= 2")
        if counts[supplier]:
            fee, fee_id = read("finance", "fixed_fees", supplier)
            discount, discount_id = read("finance", "discount_amounts", supplier)
            threshold, threshold_id = read("finance", "discount_thresholds", supplier)
            breakdown["fixed_fees"] += fee
            if quantities[supplier] >= threshold:
                breakdown["discounts"] += discount
            financial_ids = [fee_id, discount_id, threshold_id, *quantity_ids]
            money_ids.extend(financial_ids)
            cost_ids.extend(financial_ids)
    spend = breakdown["base"] + breakdown["shipping"] + breakdown["fixed_fees"] - breakdown["discounts"]
    cost = spend + breakdown["quality"] + breakdown["disruption"]
    check("risk_limit", risk <= public["risk_limit"], risk, public["risk_limit"],
          [*risk_ids, "public.risk_limit"], "Summed per-lot risk exceeds the public limit.", "summed selected lot risk <= ceiling")
    check("budget", spend <= public["budget"], spend, public["budget"], [*money_ids, "public.budget"],
          "Actual monetary spend exceeds the budget.", "base + shipping + used fixed fees - triggered discounts <= budget")
    feasible = all(item["passed"] for item in checks)
    return {"feasible": feasible, "cost": cost, "spend": spend, "risk": risk, "checks": checks,
            "violations": [item for item in checks if not item["passed"]], "cost_breakdown": breakdown,
            "cost_source_fact_ids": sorted(set(cost_ids)), "supplier_quantities": quantities,
            "supplier_lot_counts": counts}


def enumerate_oracle(case: Case) -> Oracle:
    """Enumerate every feasible allocation; pruning removes only impossible prefixes.

    No budget prefix pruning: a later quantity discount can lower monetary spend.
    Ties are exact integer ties and traversal is lexicographic.
    """
    fingerprint = case_fingerprint(case)
    p, data = case.public, case.private
    f, l, q, o = (data[role] for role in ROLES)
    eligible = [[s for s in range(6) if l["shipping_compatible"][i][s] and q["certified"][i][s]
                 and l["delivery_days"][i][s] <= p["deadlines"][i]
                 and q["defect_bps"][i][s] <= p["defect_limits_bps"][i]] for i in range(6)]
    monetary = [[f["base_quotes"][i][s] + l["shipping_costs"][i][s] for s in range(6)] for i in range(6)]
    generalized = [[monetary[i][s] + q["quality_costs"][i][s] + o["disruption_costs"][i][s]
                    for s in range(6)] for i in range(6)]
    counts, quantities, allocation = [0] * 6, [0] * 6, [0] * 6
    feasible_count, best, worst = 0, None, None
    optima, maxima = [], []

    def visit(lot, base_spend, base_cost, risk):
        nonlocal feasible_count, best, worst, optima, maxima
        if lot == 6:
            adjustment = sum(f["fixed_fees"][s] - (f["discount_amounts"][s] if quantities[s] >= f["discount_thresholds"][s] else 0)
                             for s in range(6) if counts[s])
            if base_spend + adjustment > p["budget"]:
                return
            cost = base_cost + adjustment
            candidate = tuple(allocation)
            feasible_count += 1
            if best is None or cost < best:
                best, optima = cost, [candidate]
            elif cost == best:
                optima.append(candidate)
            if worst is None or cost > worst:
                worst, maxima = cost, [candidate]
            elif cost == worst:
                maxima.append(candidate)
            return
        quantity = p["quantities"][lot]
        for supplier in eligible[lot]:
            next_risk = risk + o["risk_scores"][supplier]
            if counts[supplier] == 2 or quantities[supplier] + quantity > o["capacities"][supplier] or next_risk > p["risk_limit"]:
                continue
            allocation[lot] = supplier
            counts[supplier] += 1
            quantities[supplier] += quantity
            visit(lot + 1, base_spend + monetary[lot][supplier], base_cost + generalized[lot][supplier], next_risk)
            quantities[supplier] -= quantity
            counts[supplier] -= 1

    visit(0, 0, 0, 0)
    return Oracle(fingerprint, feasible_count, best, worst, tuple(optima), tuple(maxima), optima[0] if optima else None)


def evaluate_submission(case: Case, submission: Any, *, oracle: Oracle | None = None) -> dict[str, Any]:
    """Pure exact scoring; model errors get zero and remain distinct from feasible zero."""
    fingerprint = case_fingerprint(case)
    if oracle is not None and (not isinstance(oracle, Oracle) or oracle.case_hash != fingerprint):
        raise ValueError("The supplied oracle does not belong to this exact case.")
    valid = (type(submission) is dict and set(submission) == {"allocation"}
             and type(submission["allocation"]) is list and _allocation_valid(submission["allocation"]))
    if not valid:
        missing = submission is None
        check = {"id": "submission.shape", "passed": False, "actual": None, "limit": None,
                 "predicate": "exactly one allocation array of six integer supplier indices from 0 to 5",
                 "source_fact_ids": ["public.lots", "public.suppliers"],
                 "reason": "Final submission is missing." if missing else "Final submission has invalid format."}
        return {"format_valid": False, "missing": missing, "feasible": False, "score": 0.0,
                "cost": None, "spend": None, "risk": None, "regret": None, "optimal": False,
                "checks": [check], "violations": [check], "cost_breakdown": None, "cost_source_fact_ids": []}
    result = _assess(case, submission["allocation"])
    result.update(format_valid=True, missing=False, score=0.0, regret=None, optimal=False)
    if result["feasible"]:
        oracle = oracle or enumerate_oracle(case)
        if oracle.Cstar is None or oracle.Cmax is None or oracle.Cstar <= 0 or oracle.Cmax <= oracle.Cstar:
            raise CaseValidationError("Scoring requires positive feasible costs and a nonzero objective spread.")
        result["regret"] = result["cost"] - oracle.Cstar
        result["optimal"] = result["cost"] == oracle.Cstar
        result["score"] = min(100.0, max(0.0, float(Fraction(100 * (oracle.Cmax - result["cost"]),
                                                         oracle.Cmax - oracle.Cstar))))
    return result


def audit_critical_evidence(case: Case, plausible_plans) -> dict[str, list[dict[str, Any]]]:
    """Find a verified feasibility-changing witness per role in a fixed plan pool.

    This is a witness subset, not an exhaustive critical-fact or causal-effect
    annotation. Defaults are declared publicly before any ablation.
    """
    _validate(case.public, case.private)
    facts = {identifier: value for role in ROLES for identifier, value in fact_table(case, role).items()}
    defaults = case.public["counterfactual_defaults"]
    found = {role: [] for role in ROLES}
    for allocation in plausible_plans:
        if not _allocation_valid(allocation):
            raise ValueError("Plausible plans must contain valid allocation vectors.")
        baseline = _assess(case, allocation)
        if baseline["feasible"]:
            candidates = [identifier for identifier in baseline["cost_source_fact_ids"]
                          if identifier.startswith(("finance.discount_amounts.", "finance.discount_thresholds."))]
        else:
            candidates = sorted({identifier for check in baseline["violations"] for identifier in check["source_fact_ids"]
                                 if identifier in facts})
        for identifier in candidates:
            role, name = identifier.split(".", 2)[:2]
            if found[role]:
                continue
            default = defaults[f"{role}.{name}"]
            if default == facts[identifier]:
                continue
            counterfactual = _assess(case, allocation, {identifier: default})
            if counterfactual["feasible"] != baseline["feasible"]:
                found[role].append({"fact_id": identifier, "default": default, "allocation": list(allocation),
                                    "baseline_feasible": baseline["feasible"],
                                    "counterfactual_feasible": counterfactual["feasible"]})
        if all(found.values()):
            break
    return found


def _namespace(seed: int | str, split: str, *parts) -> bytes:
    if type(seed) not in (int, str) or (type(seed) is str and not seed):
        raise ValueError("Seed must be an integer or a nonempty private seed string.")
    if split not in SPLITS:
        raise ValueError("Unknown split namespace.")
    return hashlib.sha256(json.dumps([GENERATOR_VERSION, split, seed, *parts],
                                     separators=(",", ":")).encode()).digest()


def _random(seed, split, *parts):
    return random.Random(int.from_bytes(_namespace(seed, split, *parts), "big"))


def _plausible_pool(anchors, rng):
    plans = set(anchors)
    for anchor in anchors:
        for lot in range(6):
            for supplier in range(6):
                proposal = list(anchor)
                proposal[lot] = supplier
                if max(proposal.count(s) for s in range(6)) <= 2:
                    plans.add(tuple(proposal))
    deck = [s for s in range(6) for _ in range(2)]
    for _ in range(96):
        plans.add(tuple(rng.sample(deck, 6)))
    return tuple(sorted(plans))


def generate_case(seed: int | str, *, split: str = "development", difficulty: str = "medium",
                  case_index: int = 0, max_attempts: int = 100) -> Case:
    """Bounded, treatment-independent development generator.

    Held-out seed entropy and private storage belong to the future runner. A small
    published development seed is reproducible, not an adversarial secrecy proof.
    """
    _namespace(seed, split)
    if difficulty not in DIFFICULTIES or not _integer(case_index) or not _integer(max_attempts, 1, 1000):
        raise ValueError("Invalid generation difficulty, case index, or bounded attempt limit.")
    for attempt in range(max_attempts):
        rng = _random(seed, split, difficulty, case_index, attempt, "attributes")
        quantities = [rng.randint(2, 8) for _ in range(6)]
        deadlines = [rng.randint(5, 12) for _ in range(6)]
        limits = [rng.randint(80, 240) for _ in range(6)]
        anchors = [tuple(rng.sample(range(6), 6))]
        second = list(anchors[0])
        rng.shuffle(second)
        if tuple(second) == anchors[0]:
            second = second[1:] + second[:1]
        anchors.append(tuple(second))
        matrix = lambda low, high: [[rng.randint(low, high) for _ in range(6)] for _ in range(6)]
        probability = .90 if difficulty == "medium" else .78
        finance = {"base_quotes": matrix(80, 220), "fixed_fees": [rng.randint(10, 60) for _ in range(6)],
                   "discount_amounts": [rng.randint(10, 45) for _ in range(6)],
                   "discount_thresholds": [rng.randint(2, 14) for _ in range(6)]}
        finance["discount_thresholds"][rng.randrange(6)] = 1
        logistics = {"delivery_days": [[max(0, deadlines[i] + rng.randint(-4, 3)) for _ in range(6)] for i in range(6)],
                     "shipping_costs": matrix(5, 40),
                     "shipping_compatible": [[rng.random() < probability for _ in range(6)] for _ in range(6)]}
        quality = {"defect_bps": [[max(0, limits[i] + rng.randint(-100, 100)) for _ in range(6)] for i in range(6)],
                   "quality_costs": matrix(5, 60),
                   "certified": [[rng.random() < probability for _ in range(6)] for _ in range(6)]}
        operations = {"capacities": [0] * 6, "risk_scores": [rng.randint(2, 15) for _ in range(6)],
                      "disruption_costs": matrix(5, 65)}
        for supplier in range(6):
            required = max(quantities[plan.index(supplier)] for plan in anchors)
            operations["capacities"][supplier] = required + rng.randint(0, 6 if difficulty == "medium" else 3)
        for plan in anchors:
            for lot, supplier in enumerate(plan):
                logistics["delivery_days"][lot][supplier] = rng.randint(0, deadlines[lot])
                logistics["shipping_compatible"][lot][supplier] = True
                quality["defect_bps"][lot][supplier] = rng.randint(0, limits[lot])
                quality["certified"][lot][supplier] = True
        public = {"lots": list(LOTS), "suppliers": list(SUPPLIERS), "quantities": quantities,
                  "deadlines": deadlines, "defect_limits_bps": limits, "budget": 10**9,
                  "risk_limit": sum(operations["risk_scores"]) + rng.randint(0, 8 if difficulty == "medium" else 3),
                  "max_lots_per_supplier": 2}
        case = Case(public, {"finance": finance, "logistics": logistics, "quality": quality, "operations": operations})
        case.public["budget"] = max(_assess(case, plan)["spend"] for plan in anchors)
        oracle = enumerate_oracle(case)
        if (oracle.feasible_count < 2 or oracle.Cstar is None or oracle.Cstar <= 0
                or oracle.Cmax - oracle.Cstar < MIN_OBJECTIVE_SPREAD):
            continue
        plans = _plausible_pool(anchors, _random(seed, split, difficulty, case_index, attempt, "plausible-plans"))
        witnesses = audit_critical_evidence(case, plans)
        if not all(witnesses.values()):
            continue
        provenance = {"generator_version": GENERATOR_VERSION, "split": split, "difficulty": difficulty,
                      "difficulty_calibrated": False, "case_index": case_index, "generation_attempt": attempt + 1,
                      "namespace_hash": _namespace(seed, split, difficulty, case_index).hex(),
                      "case_hash": oracle.case_hash, "plausible_plans": [list(plan) for plan in plans],
                      "critical_evidence": witnesses, "critical_evidence_scope": "per-role feasibility witness subset",
                      "minimum_objective_spread": MIN_OBJECTIVE_SPREAD}
        return Case(case.public, case.private, provenance)
    raise GenerationError("No admissible v2 case found within the declared attempt bound.")


def generate_block(seed: int | str, *, split: str = "development", block_index: int = 0) -> tuple[Case, ...]:
    """Six unique cases, three per prototype difficulty; positions balance in pairs."""
    if not _integer(block_index):
        raise ValueError("Block index must be a nonnegative integer.")
    difficulties = ("medium", "hard") if block_index % 2 == 0 else ("hard", "medium")
    cases = tuple(generate_case(seed, split=split, difficulty=difficulties[index % 2],
                                case_index=block_index * 6 + index) for index in range(6))
    if len({case_fingerprint(case) for case in cases}) != 6:
        raise GenerationError("Generated block did not contain six unique cases.")
    return cases
