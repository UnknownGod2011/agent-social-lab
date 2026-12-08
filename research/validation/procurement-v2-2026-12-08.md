# BTT-003 standalone task verification

Starting main: `93a7138f1972bcd8f3967c4bd2dc63601b577970`.
Work branch: `research/btt-work`. The lead claimed a compare-and-swap lease before
delegation. The implementer owned the task module and focused tests; a different
worker owned the independent reference mathematics and adversarial/grid tests.
Root reviewed integration and retained the existing application architecture.

## Scope delivered

The new `procurement_allocation_v2` module contains validated private cases, a
versioned deterministic generator, six-case blocks, role-specific copied views,
integer constraint/cost evaluation, exact feasible extrema and ties, strict final
submission scoring, and case-bound oracle checks. The implementation contract is
in `docs/PROCUREMENT_V2.md`.

The module is deliberately separate from the v1 application. It does not yet
provide five-condition scheduling, free informal dialogue, live model experiments,
full end-to-end tool isolation or UI controls. No existing runtime source was
changed in this milestone. No external task data was copied or model calls made.
The global study fingerprint includes added engine modules, so its value changes.
Existing registered studies must use their original matching checkout; the
implementation-mismatch guard is retained, without migrating old manifests.

## Independent evidence

The implementation's 35 focused tests passed in 5.03 seconds. Independent
hand-constructed/adversarial tests passed 45 tests in 3.02 seconds, with the grid
deselected. The grid passed separately in 102.20 seconds; it was collected before
the final optimized-Python refusal test was added, with unchanged mathematical
code. The final release run below exercises the complete collection together.

The independent reference uses no production scoring or enumeration helper.
Four fixtures also compare against all 46,656 raw assignments without prefix
pruning. An analytically open case has exactly 29,520 feasible assignments under
the two-lot supplier limit. A discount fixture starts with a quote above budget,
then correctly becomes affordable when a later lot triggers a quantity discount.

The aggregate-only report is
[`procurement-v2-fixtures-2026-12-08.json`](procurement-v2-fixtures-2026-12-08.json).

| Check | Observed result |
| --- | --- |
| Unique generated fixtures | 1,000, 250 per namespace label |
| Exact extrema, feasible counts and all tied solutions | Production and reference agree for every fixture |
| Independent score comparisons | 2,990 |
| Independently verified per-role relevance witnesses | 4,000 |
| Fixtures with tied optima | 21 |
| Feasible assignments per fixture | 2–771 |
| Generalized-cost spread | 50–741 synthetic units |
| Maximum generator rejection attempt reached | 13, below the configured bound of 100 |

Fixture digest:
`b0e80b0612c7e46277da2a220625d94aebd20416eca869da50b08c06a0c1bb5a`.

Every namespace here is a **development-only software fixture**, including labels
pilot, confirmatory and external. These are not study observations or external
benchmark validation. Future cohorts require fresh private manifests and seeds.

## Limits that must stay visible

The generator repairs two randomly chosen feasible permutation anchors, sets
capacity to admit them and chooses budget from their spend. Costs are sampled
independently, so an optimum is not directly planted; repaired edges nevertheless
introduce structural bias. Medium/hard labels are provisional. Full-information,
public-only and restricted-role baselines must calibrate difficulty before pilots.

The four relevance witnesses are a subset of feasibility-changing facts. They are
not an exhaustive importance list, a validated process-metric denominator, or proof
of causal information use. The future harness must separately enforce tool,
memory, API, UI and cross-case boundaries. Exact software scoring does not prove
scientific validity or a small-talk benefit.

## Parallel research evidence

`research/literature/closest-work.md` records twelve related papers, exact reading
coverage and overlap/control concerns. Most records still need full methods and
prompt inspection. `research/opportunities.md` verifies CSCW rolling submissions,
the AAMAS demonstration deadline and the merely recommended workshop date against
official calls. BTT-002 remains in progress; no novelty or venue-fit approval is
claimed. Researcher guidance on goals, evaluation, scope and ethics is still needed.

## Final release gate

`scripts/build_public_release.py` passed locally on 2026-12-08:

- 250 backend tests passed in 139.68 seconds, including the complete independent grid.
- The frontend framing test and TypeScript/Vite public production build passed.
- Isolated mock replay generation and static-only artifact validation passed: 522 files, no backend functions. Mock replay is demonstration data, not research observations.
- Existing Starlette/httpx deprecation, npm proxy-configuration and large-bundle warnings remain; none failed the gate.

## Remote acceptance and continuation

Source commit: `a6a44f8d6131710b23f3a5549f499a28e2546415`.
[PR #4](https://github.com/UnknownGod2011/agent-social-lab/pull/4) merged as
`cade7b959e3bd2b27f54368be72e7011c13a87f4` on 2026-12-08.
[Research CI run 48080517736](https://github.com/UnknownGod2011/agent-social-lab/actions/runs/48080517736)
passed: 250 tests in 179.62 seconds, frontend framing/build and 522-file static
release validation. GitGuardian passed. CodeRabbit skipped review; independent
worker review and lead integration review supplied the actual code review, not
that skipped check. The final independent documentation/scope review found no
blocking issue. Exact supplied-credential scanning passed for all eleven changed
files before commit.

BTT-003 is accepted. BTT-002 is the next task: complete the closest-method/prompt
and version/license audit before scheduling the five-condition study. The follow-up
matrix adds inspected HiddenBench methods and pinned artifact details, keeping
remaining research gaps visible. Role witnesses do not require or imply unique
optima; tied optima remain supported.

No live provider inference or deployment was performed. The static output is
release preparation; the existing Vercel integration remains unverified.
