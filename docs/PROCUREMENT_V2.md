# Procurement allocation v2: implementation contract

`engine/procurement_v2.py` is a standalone task and exact evaluator. It is not yet
connected to the live API, scheduler, study registry or public replay. Legacy
`supplier_selection_v1` remains unchanged. Five-condition scheduling and model
experiments are separate roadmap phases.

The existing study fingerprint includes every Python module in `engine/`, so adding
this module changes the global implementation hash even before integration. Run
previously registered studies from their original matching checkout; do not bypass
the mismatch guard or rewrite old manifests. New registrations use the new hash.

## Decision and information

A team assigns each of six lots to one of six suppliers. There are 46,656 possible
assignments before constraints. The public case specifies quantities, deadlines,
defect-rate ceilings, monetary budget, risk ceiling, and a maximum of two lots per
supplier. Four private views divide the evidence:

| Role | Private information |
| --- | --- |
| Finance | Lot quotes, supplier fixed fees, discount amounts and quantity thresholds |
| Logistics | Delivery days, shipping cost and shipment compatibility |
| Quality | Defect rates, expected quality costs and certification |
| Operations | Quantity capacity, per-lot supplier risk and expected disruption costs |

All amounts are integers. Quotes, shipping and expected losses are **lot-level**
amounts; they are not multiplied by quantity. Quantities determine capacity and
discount eligibility. Fixed fees apply once to each used supplier. An eligible
quantity discount also applies once. Risk is charged in points for every selected
lot, separately from expected monetary disruption cost.

Actual spend is quotes + shipping + fixed fees − discounts. Generalized cost adds
expected quality and disruption costs. Feasibility requires compatibility,
certification, all lot-level limits, supplier capacity, the two-lot limit, the
risk ceiling and the actual-spend budget. The evaluator records every predicate,
its relevant fact IDs and any violation reason.

## Exact score and invalid outputs

The final submission schema is exactly `{"allocation": [0, 1, 2, 3, 4, 5]}`:
six zero-based supplier indices in lot order. Each element must be an integer
from zero through five; booleans, strings, extra fields and implicit coercion are
rejected. The future coordinator prompt must supply this schema explicitly.

The controller computes the minimum feasible generalized cost `Cstar` and maximum
feasible cost `Cmax`. A feasible plan of cost `C` receives
`100 * (Cmax - C) / (Cmax - Cstar)`. Integer cost comparisons preserve all tied
optima, and the canonical optimum is lexicographic. Missing, malformed and
infeasible decisions receive zero. The worst feasible decision also receives
zero, so analysis must retain the separate format, missingness and feasibility
flags. Cost regret is reported separately.

The solver explores every feasible branch of the finite assignment space. It
prunes only impossible eligibility, capacity, lot-count and nonnegative-risk
prefixes. It checks monetary budget after completing an allocation: a later lot
can trigger a discount and rescue an apparently over-budget prefix. The optional
oracle is bound to the exact case fingerprint; stale or cross-case values fail.

## Generator gates and their limits

Versioned deterministic generation uses separate namespace labels, case indices
and prototype difficulty labels. It constructs randomized feasible anchors, then
rejects cases without at least two feasible choices, positive minimum cost, a
cost spread of at least 50 synthetic units, and a verified feasibility-changing
fact for each role. Rejection is bounded; a failed generator raises an error.
The 50-unit floor is an engineering nondegeneracy setting, not a validated
meaningful effect size. Anchors are private and are not forced to be optimal.
Repairing their eligible edges and sizing capacity/budget to admit them creates
structural bias toward those edges and permutation-shaped plans. Calibration
must test that construction against public-only and single-role baselines; this
version does not claim an unbiased sample of every possible procurement problem.

Each relevance witness changes one fact to its predeclared public default in a
fixed, treatment-independent plausible-plan pool. This proves a narrow fact
sensitivity property. It is a **witness subset**, not an exhaustive critical-fact
list, a process-metric denominator, or evidence that an agent used that fact.
The later measurement/codebook phase must define and validate those quantities.

Blocks have six unique cases, three for each prototype difficulty, with positions
balanced across even/odd block indices. Labels are explicitly uncalibrated. The
generator does not establish that full-information models can solve the tasks or
that isolated models fail. Baseline calibration must establish useful difficulty
without choosing cases based on a favorable small-talk effect.

## Isolation and reproducibility

`role_view(case, role)` returns copied public fields and only that role's semantic
fact table. It excludes provenance, seed material, case fingerprints, solver
answers and relevance diagnostics. A controller-supplied case alias must be
independent of hidden seed material. Case construction owns copies of its inputs;
evaluators revalidate nested data, and views cannot mutate the source case.

Case objects, provenance and oracle objects stay controller-side. This projection
is not an operating-system sandbox; the future harness must restrict tools, files,
cross-role memory, UI endpoints and subsequent-case access too. Small published
test seeds do not provide adversarial secrecy. Actual held-out manifests require
fresh high-entropy seeds kept out of agent contexts.

The independent audit uses every namespace label to test separation. **All audit
cases are software-test fixtures**, including those labeled pilot, confirmatory
and external. They are not collected study data or an external benchmark; never
reuse them as a held-out research cohort.

```sh
PYTHON_DOTENV_DISABLED=1 .venv/bin/python -m pytest tests/test_procurement_v2.py tests/test_procurement_v2_reference.py
.venv/bin/python scripts/validate_procurement_v2.py --per-split 250
```

The audit independently recomputes feasible extrema, tied solutions, representative
scores, role views and declared relevance witnesses. It emits aggregate evidence
and a fixture digest, not private casebooks. No model calls or provider credentials
are required. See the validation report linked from GOAL for observed results.
