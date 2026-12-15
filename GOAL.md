# Beyond Task Talk — authoritative project state

**Goal:** produce a novel, rigorous, reproducible research paper about whether informal
communication improves evidence integration and collective performance in LLM teams.
The project is research infrastructure; animation is a way to inspect it.

**Owner:** Tanush Shah, collaborating with Dr. Gao. **Status:** development started;
proposed methodology, no confirmatory findings. **Tracking:** [issue #1](https://github.com/UnknownGod2011/agent-social-lab/issues/1).

This file is the source of truth for objectives, task state, dependencies, next action
and blockers. The original 5,600-word proposal is preserved byte-for-byte in
[design-v0.1.md](research/protocol/design-v0.1.md), SHA-256
`5ffeb7ffe291751ad893048d579dcda3c62de1f48810a2955399fba601b253d4`.
That archive is a **historical proposal**, including its then-unverified access,
publication and cost assumptions. This file's current state supersedes its task
statuses. The design is not preregistration or proof of novelty; BTT-002 must verify
its citations and venue claims before they appear as evidence in a manuscript.

## Worker state

Only this JSON block defines machine task state. Run `python scripts/validate_goal.py`
after every update. Evidence must be real versioned files. `review` is implemented
and tested; `done` requires acceptance and landed code (or completed read-only audit).

<!-- btt-state:start -->
```json
{
  "schema_version": 1,
  "repository": "UnknownGod2011/agent-social-lab",
  "baseline_sha": "06ef2a819d9a29bd89361c5528816ace67d8aba6",
  "protocol_status": "proposed",
  "automation_enabled": true,
  "automation_id": "Automation_d4d0b492bebc81918c7637152190a84e",
  "active_branch": "research/btt-work",
  "active_pr": null,
  "tracking_issue": 1,
  "lease": {
    "run_id": "btt-methods-20261215-111918",
    "acquired_at": "2026-12-15T11:19:18+00:00",
    "expires_at": "2026-12-15T12:19:18+00:00"
  },
  "credentials_status": "session_only",
  "automated_live_calls_enabled": false,
  "automated_live_budget_usd": 0,
  "next_task": "BTT-002",
  "next_action": "Continue BTT-002 with full methods/prompts for AntEval (L8), Social Psychology View (L11) and cheap-talk cooperation (L10), then exact-version artifact/license checks and unresolved L2 deposit lineage. L1 now has a pinned full-method/artifact follow-up. Record remaining construct/venue decisions for the researchers; do not claim novelty or borrow effect sizes. No live studies.",
  "priority_order": [
    "BTT-001",
    "BTT-000",
    "BTT-003",
    "BTT-002",
    "BTT-015",
    "BTT-004",
    "BTT-005",
    "BTT-006",
    "BTT-007",
    "BTT-008",
    "BTT-009",
    "BTT-010",
    "BTT-011",
    "BTT-012",
    "BTT-013",
    "BTT-014",
    "BTT-016",
    "BTT-017"
  ],
  "blockers": [
    {
      "id": "durable-secrets",
      "scope": "automated-live-provider-calls",
      "owner": "repository owner",
      "detail": "Connected GitHub tools can modify code but do not expose secret-store writes. Browser extension retry still reports that the originating browser context is required. Session credentials are not durable; offline engineering and verification continue. No repeated setup notification needed."
    },
    {
      "id": "study-freeze",
      "scope": "confirmatory-data-collection",
      "owner": "researchers",
      "detail": "Pilot, power, construct/ethics review and preregistration are still pending. The proposal is not a registered study."
    },
    {
      "id": "vercel-connection",
      "scope": "verified-automatic-public-deployment",
      "owner": "repository owner",
      "detail": "Repository root static build is prepared. Existing Vercel Git integration, project root/build overrides and promotion checks require signed-in project access, which the user deferred. Do not claim deployment without a matching receipt."
    }
  ],
  "last_checkpoint": {
    "date": "2026-12-08",
    "summary": "BTT-003 accepted and merged in PR #4 at cade7b959e3bd2b27f54368be72e7011c13a87f4 after independent review and successful Research CI 48080517736 (250 tests, frontend and static release gates). The 1000-fixture audit agrees with independent scoring. BTT-002 remains in progress: 12-paper matrix, pinned HiddenBench methods/artifact review and official opportunity tracker; other full methods/licenses and researcher decisions remain. No live experiments or verified deployment.",
    "evidence": [
      "research/validation/procurement-v2-2026-12-08.md",
      "research/validation/procurement-v2-fixtures-2026-12-08.json",
      "research/opportunities.md",
      "research/literature/closest-work.md"
    ]
  },
  "tasks": {
    "BTT-000": {
      "status": "done",
      "depends_on": [
        "BTT-001"
      ],
      "acceptance": "Project-aware Gemini pool, persisted cooldowns, bounded observable retries, CI, validated worker state; all checks pass and changes merge.",
      "evidence": [
        "research/validation/foundation-2026-12-08.md",
        "research/validation/provider-smoke-2026-12-08.json"
      ]
    },
    "BTT-001": {
      "status": "done",
      "depends_on": [],
      "acceptance": "Record exact baseline SHA, architecture, limitations and reproducible baseline test/build results.",
      "evidence": [
        "research/validation/baseline-2026-12-08.md"
      ]
    },
    "BTT-002": {
      "status": "in_progress",
      "depends_on": [
        "BTT-001"
      ],
      "acceptance": "Primary-source matrix verifies novelty overlap, construct definitions, dataset licenses, target venue fit and current official deadlines; record researcher decisions still needed.",
      "evidence": [
        "research/opportunities.md",
        "research/literature/closest-work.md"
      ]
    },
    "BTT-003": {
      "status": "done",
      "depends_on": [
        "BTT-000"
      ],
      "acceptance": "Implement procurement_allocation_v2 as a separate version, deterministic seeded generator and independent exact evaluator; verify constraints, ties, score formula, missing outputs, role isolation and at least 1000 generated fixtures.",
      "evidence": [
        "research/validation/procurement-v2-2026-12-08.md",
        "research/validation/procurement-v2-fixtures-2026-12-08.json"
      ]
    },
    "BTT-004": {
      "status": "todo",
      "depends_on": [
        "BTT-002",
        "BTT-003"
      ],
      "acceptance": "Implement A/B/C/D/E in v2 with fresh facts after intervention, yoked C-to-D dialogue, equal formal work, explicit response-invalid policy, bounded memory and isolation tests.",
      "evidence": []
    },
    "BTT-005": {
      "status": "todo",
      "depends_on": [
        "BTT-004"
      ],
      "acceptance": "Durable event/manifests, stable IDs, raw-to-score lineage, provider usage and retry accounting; crash, timeout and idempotency tests pass.",
      "evidence": []
    },
    "BTT-006": {
      "status": "todo",
      "depends_on": [
        "BTT-005"
      ],
      "acceptance": "Headless CLI has offline dry-run, budget projection, one-block execution and explicit resume; live check only with durable secret injection and approved cap.",
      "evidence": []
    },
    "BTT-007": {
      "status": "todo",
      "depends_on": [
        "BTT-005"
      ],
      "acceptance": "Evidence coverage and integration codebook, metric fixtures, outcome-blind coding rubric and research monitor; audit labels before claiming measurement validity.",
      "evidence": []
    },
    "BTT-008": {
      "status": "todo",
      "depends_on": [
        "BTT-002",
        "BTT-006",
        "BTT-007"
      ],
      "acceptance": "Calibrate difficulty using separate development baselines, pass task/fidelity gates without using treatment superiority; record ethics/license decision.",
      "evidence": []
    },
    "BTT-009": {
      "status": "todo",
      "depends_on": [
        "BTT-008"
      ],
      "acceptance": "Run separately labeled 15-block-per-model pilot only under recorded budget; report failures, fidelity, variance, consumption and runtime.",
      "evidence": []
    },
    "BTT-010": {
      "status": "todo",
      "depends_on": [
        "BTT-009"
      ],
      "acceptance": "Simulate power, freeze final sample, models, prompts, seeds, exclusions, code/analysis; researcher approval and timestamped preregistration required.",
      "evidence": []
    },
    "BTT-011": {
      "status": "todo",
      "depends_on": [
        "BTT-010"
      ],
      "acceptance": "Execute authorized primary cohort with immutable artifacts, checkpointing, budget/model-drift gates and reconciliation.",
      "evidence": []
    },
    "BTT-012": {
      "status": "todo",
      "depends_on": [
        "BTT-010"
      ],
      "acceptance": "Execute authorized independent Gemini replication with same design, separate seeds and equivalent audit gates.",
      "evidence": []
    },
    "BTT-013": {
      "status": "todo",
      "depends_on": [
        "BTT-010"
      ],
      "acceptance": "License-reviewed external benchmark adaptation selected before outcomes; clearly separate exploratory transfer from powered main evidence.",
      "evidence": []
    },
    "BTT-014": {
      "status": "todo",
      "depends_on": [
        "BTT-011",
        "BTT-012",
        "BTT-013"
      ],
      "acceptance": "Frozen analysis reports all contrasts, uncertainty, failures, multiplicity, costs and sensitivity; independent raw-data recomputation agrees.",
      "evidence": []
    },
    "BTT-015": {
      "status": "todo",
      "depends_on": [
        "BTT-002"
      ],
      "acceptance": "Human-reviewed manuscript outline, related work and methods with source/artifact mapping and AI-use log; no unobserved results.",
      "evidence": []
    },
    "BTT-016": {
      "status": "todo",
      "depends_on": [
        "BTT-014",
        "BTT-015"
      ],
      "acceptance": "Populate manuscript from verified artifacts, review limitations and release/anonymity requirements, obtain coauthor signoff.",
      "evidence": []
    },
    "BTT-017": {
      "status": "todo",
      "depends_on": [
        "BTT-016"
      ],
      "acceptance": "Resolve independent review findings; validate current venue rules; authors control submission and presentation commitments.",
      "evidence": []
    }
  },
  "automation_status": {
    "schedule": "hourly",
    "timezone": "Asia/Kolkata",
    "enabled_confirmed": true,
    "first_scheduled_run_verified": false,
    "environment": "inherited; runtime details were not returned at creation"
  },
  "notifications": [
    {
      "key": "foundation-merged-hourly-enabled",
      "channel": "email",
      "date": "2026-12-08",
      "status": "sent",
      "summary": "Verified foundation merge and hourly activation; durable-secret and Vercel access remain deferred. Do not repeat this notice unless status changes."
    },
    {
      "key": "procurement-v2-merged-research-handoff",
      "channel": "chat",
      "date": "2026-12-08",
      "status": "sent",
      "summary": "Reported PR #4 merge, independent 1000-fixture audit and passing local/remote release gates in active chat. Do not send a duplicate email for this milestone."
    }
  ]
}
```
<!-- btt-state:end -->

## One research design

Use a separate **procurement_allocation_v2** task: four agents hold different
finance, delivery, quality and operational facts about allocating six purchase
lots among six suppliers. Fresh synthetic data prevents memorized solutions.
Public constraints and private facts jointly determine feasibility and generalized
cost. An independent exact evaluator enumerates all 46,656 allocations and scores
submitted decisions. It is never available to agents. The proposal specifies
objective units, score formula, constraints, ties, case generation and data schema.
Before freezing, verify that feasible-score normalization and critical-evidence
metrics behave sensibly on development cases; do not tune to favor small talk.

The five arms are A work-only, B private reflection, C reciprocal informal
work-adjacent conversation, D reading a matched C transcript with comprehension
calls, and E structured formal discussion of the same vignettes. Intervention
happens before new private case facts are revealed. Current-case facts never enter
the intervention; previous task facts are excluded from intervention prompts.
All arms receive equal formal work opportunities, role prompts and tools.

Primary contrast: **C versus E**, the effect of an informal versus formal protocol.
D helps investigate participation versus exposure, but its comprehension calls
make it an exposure-plus-comprehension control. Neither comparison isolates pure
emotional warmth. Vignettes concern fictional work experiences, uncertainty,
questioning and collaboration preferences. Do not script the expected benefit.
No arbitrary energy, mood or relationship bonuses. No Instagram accounts or real
purchasing. LLM mental states are not measured.

Each team completes six cases. Per proposed case: eight intervention calls in
B/C/D/E, four private initial proposals, twelve formal work turns and one final
coordinator decision. A has no extra intervention calls. Use bounded deterministic
history and preserve equal information access. Explicitly separate invalid model
answers from infrastructure failures; v2 may not obtain unlimited retries for bad
answers. Keep v1 behavior versioned for reproduction.

## Measurement and analysis

Primary outcome is team-mean objective decision score (0–100 across six cases),
with feasibility, optimum rate and cost regret reported separately. Process data:
private evidence correctly shared, evidence respected by the final allocation,
questions routed to the right role, corrections after contradiction, premature
agreement, tokens, attempts, elapsed time and estimated/billed cost. Evidence IDs
are traceability aids, not proof that information causally changed a decision.
Use a frozen coding rubric and a manually audited sample for interpretive labels.

Record source commit/config/prompt hashes, role and case IDs, randomization,
requested/returned model, structured and raw visible messages, immutable outcomes,
provider attempts, uncertainty and versioned prices. Never store hidden reasoning
or secrets. Persist raw logs outside Git; version schemas, manifests, checksums and
analysis scripts. The UI reads recorded data; headless runs are authoritative.

Plan: separate calibration, 15 pilot blocks per model, then provisional 120 matched
blocks per model across five arms (1,200 main teams). Pilot variance and a 5-point
meaningful difference inform final power. The paired block is the unit of analysis;
messages and six cases are not independent repetitions. Report effect estimates
and confidence intervals, prespecified multiplicity control, missing-data bounds,
model replication and clearly labeled exploratory mechanisms/transfer. Null and
harmful effects remain valid findings; no significance-seeking task/seed selection.

DeepSeek is the primary family; Gemini is the replication. Existing code defaults
to `deepseek-flash` and `gemini-3.5-flash-lite`. The original proposal names Gemini
3.1 Flash-Lite as a candidate; final endpoint selection is a pilot/freeze decision,
not a silent runtime fallback. Every run pins its configured identifier/settings
and records returned versions. Do not resume old registered blocks under new code.

## Verified architecture and current gap

Baseline is a Python FastAPI API (`api/`), domain and scheduler (`engine/`), REST
adapters (`providers/`), SQLite event ledger (`storage/`), React/TypeScript/Vite
frontend (`web/`) and scripts/tests. It has **three arms** and
`supplier_selection_v1`, not the proposed five-arm allocation study. A standalone
[procurement v2 core](docs/PROCUREMENT_V2.md) now implements generated cases, private
role views and independently checked exact scoring. Its 1,000 audited fixtures are
software tests, not pilot data. It is not yet connected to the API or study runner.
Existing small talk selects catalog utterances. Free reciprocal work-adjacent
conversation, formal and yoked controls, runner integration and revised analysis
are still to be built. Prototype difficulty needs baseline calibration; per-role
relevance witnesses are not an exhaustive process-metric denominator.
Preserve legacy replay and study implementation hashes. Add v2 rather than silently
relabeling old runs. Do not rebuild the frontend or move working directories.

Baseline verification: 67 backend tests, 1 frontend framing test and production
build pass at the recorded SHA. See evidence for the runtime proxy accommodation
and existing build/deprecation warnings. No benchmark effect or publication claim
follows from these software checks.

## Development sequence and acceptance

The state block contains the complete BTT-000 through BTT-017 roadmap and dependencies.
Provider reliability and research CI are established. The separate exact v2 core
is accepted and merged in [PR #4](https://github.com/UnknownGod2011/agent-social-lab/pull/4); the next research gate is full closest-method/prompt comparison,
construct definitions and exact-version license review. Follow with
five-arm scheduling, instrumentation, headless execution and process metrics.
Calibration/pilot lead to power analysis, researcher review and protocol freeze;
only then execute main and replication cohorts. Build the manuscript from verified
sources and actual analysis artifacts alongside implementation.

Acceptance is evidence-based: correct oracle, isolated information, matched work,
valid measurements, statistically justified sample, frozen analysis, reproducible
artifacts, independent code/analysis review and author-approved claims. Do not assign
an unsupported “10/10.” Mark gaps explicitly and fix them.

## Automation, maintenance and budget

Read [AGENTS.md](AGENTS.md) and [the worker contract](research/automation/WORKER.md).
Use one active task branch/PR, expected-SHA updates, a 60-minute lease and checkpoint
within 45 minutes. Read back uncertain writes. Record tests, artifacts, current
blockers and exact next action. No empty documentation commits or repeated blocker
notifications. Ordinary validated engineering can progress autonomously; frozen
methodology, large paid studies and manuscript submission retain human gates.
No automatic paid calls until durable secret injection and a total cap are recorded.
The initial session's bounded credential smoke tests are separate from experiments.

The original main-study estimate (264–550M tokens, $100–300 research API spend,
45–75 researcher hours) is a planning assumption, **not a measured budget or spend
authorization**. Recalculate from pilot using the chosen models, actual prompt
sizes, attempted requests and current prices. Development-model billing is separate.
All runtimes must enforce study/global caps and checkpoint on depletion.

## Paper and opportunities

[Manuscript workspace](research/manuscript/README.md) starts with an evidence-backed
outline. Write methods only after their implementation is verified; fill results
only from frozen analysis outputs. Verify source metadata and maintain claim links.
Dr. Gao and Tanush control interpretation, authorship, disclosure and submission.
CSCW/PACM HCI is the proposed target, conditional on scope review. The
[opportunity tracker](research/opportunities.md) records verified rolling CSCW
submissions and the AAMAS 2027 demo deadline; the workshop date is explicitly a
recommendation pending individual CFPs. The [closest-work matrix](research/literature/closest-work.md)
records twelve papers and reading coverage. BTT-002 remains incomplete until full
methods/prompts and reuse licenses are reviewed. Track opportunities weekly, not
by scraping every hour; recheck the selected official call before submission.

## Human decisions that remain

Durable secret provisioning is the immediate operations blocker for future hosted
live calls; it does not block development. Before pilot/freeze, confirm supervisor
agreement on construct/control wording, ethics and data licenses, meaningful effect,
publication fit and spending. Before main data collection, approve preregistration
and sample size. Before submission, all authors review the paper and obligations.

