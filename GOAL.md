# Beyond Task Talk — authoritative project state

**Current goal:** test whether pre-task conversation changes how four-agent
software teams handle a new requirement, especially when its details are split
between roles. Read the [website study plan](research/protocol/website-v1.md).
The four-department pilot replaces the earlier five-condition proposal as the
active direction. Private reflection is removed from this protocol.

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
  "lease": null,
  "credentials_status": "session_only",
  "automated_live_calls_enabled": false,
  "automated_live_budget_usd": 0,
  "next_task": "BTT-002",
  "next_action": "BTT-002. Review construct validity, measurement reliability, literature overlap and the proposed replication with the researchers. Preserve the single completed workshop and manuscript offline. No further inference. Keep benchmark extensions paused. No protocol freeze or submission.",
  "priority_order": [
    "BTT-001",
    "BTT-000",
    "BTT-003",
    "BTT-018",
    "BTT-020",
    "BTT-021",
    "BTT-022",
    "BTT-019",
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
      "id": "generated-site-isolation",
      "scope": "executing-untrusted-websites",
      "owner": "grader maintainers",
      "detail": "Only the pinned, supervised workshop guest in research/validation/meeting-path.md was qualified for its limited scope. The earlier Docker driver remains ineligible for generated sites. Review isolation and requalify before any extension or runtime change."
    }
  ],
  "last_checkpoint": {
    "date": "2026-12-21",
    "summary": "BTT-022 completed under PR #12, merge e263402. Independent engineering review and fixes, 379 Python tests, framing, build, state validation and eight authored guest controls passed. GitHub runs 50772826687 and 50773894622 passed. Verified static release. First production navigation timed out at 18 seconds. Two subsequent public scripted history checks passed at the same limit. Cause unconfirmed. Private workshop evidence and exploratory manuscript excluded from Git and Vercel. No additional study authorized.",
    "evidence": [
      "research/validation/meeting-path.md",
      "research/manuscript/website-study.md",
      "research/literature/closest-work.md",
      "research/opportunities.md"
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
        "research/literature/closest-work.md",
        "research/validation/board-2026-12-15.md"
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
      "status": "blocked",
      "depends_on": [
        "BTT-002",
        "BTT-003"
      ],
      "acceptance": "Implement A/B/C/D/E in v2 with fresh facts after intervention, yoked C-to-D dialogue, equal formal work, explicit response-invalid policy, bounded memory and isolation tests.",
      "evidence": [
        "engine/board/protocol.py",
        "tests/test_board_protocol.py",
        "research/validation/board-2026-12-15.md"
      ],
      "blocker": "The website study supersedes five-condition procurement integration. Keep it only as a historical proposal unless the authors explicitly reopen it."
    },
    "BTT-005": {
      "status": "todo",
      "depends_on": [
        "BTT-019"
      ],
      "acceptance": "Web-team durable ledgers, role and artifact lineage, attempt and actual token cost accounting, crash recovery and idempotent resumption checks. Keep development manifests distinct from locked ones.",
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
      "acceptance": "Only after approval, run the six-brief, four-department, two-setting feasibility pilot, with one model family. Report failures, fidelity, costs and uncertainty. Never treat the 48 team builds as 48 independent briefs.",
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
      "status": "in_progress",
      "depends_on": [
        "BTT-002"
      ],
      "acceptance": "Human-reviewed CHI prototype or pilot draft and new full-paper plan. Maintain a separate claim map and AI assistance log for website work, with no unsupported behavioral results.",
      "evidence": [
        "research/manuscript/README.md",
        "research/manuscript/paper.tex",
        "tests/test_board_artifacts.py",
        "research/manuscript/website-study.md"
      ]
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
    },
    "BTT-018": {
      "status": "done",
      "depends_on": [
        "BTT-001"
      ],
      "acceptance": "Four-department web-app pilot scaffold with independent same-commit Git workspaces, delayed split/shared changes, a trusted browser test and documented study design. Preserve prior evidence. No live inference.",
      "evidence": [
        "research/protocol/website-v1.md",
        "research/protocol/website-v1.json",
        "engine/webstudy.py",
        "scripts/website_lab.py",
        "scripts/audit_webstudy.py",
        "web/src/WebsiteStudy.tsx",
        "tests/test_webstudy.py",
        "web/tests/workshop.html",
        "research/validation/website-2026-12-15.md"
      ]
    },
    "BTT-019": {
      "status": "blocked",
      "depends_on": [
        "BTT-018"
      ],
      "acceptance": "For the six draft briefs, build role-neutral interface contracts, independent graders and fault controls, safe disposable execution and isolation tests. Separate all unpublished material from the controller view. No model calls.",
      "evidence": [
        "research/validation/transfer-2026-12-21.md",
        "research/protocol/transfer-v1.json",
        "tests/test_transfer.py",
        "web/scripts/check-sites.mjs",
        "web/scripts/grader/disposable.mjs",
        "research/protocol/holds-v1.json",
        "web/scripts/grader/holds.mjs",
        "research/validation/holds-2026-12-21.md"
      ],
      "blocker": "Owner paused remaining benchmarks for the meeting demo. On resumption start discount thresholds, then refunds, dependencies and archive recovery. Untrusted app isolation remains gated."
    },
    "BTT-020": {
      "status": "done",
      "depends_on": [
        "BTT-018"
      ],
      "acceptance": "Version the four-team preparation study with optional open small talk. Add a website project history, replayable public messages and separate verified software checks from AI outcomes. Maintain the methods manuscript and worker guidance. No live calls.",
      "evidence": [
        "research/protocol/website-v1.md",
        "engine/webstudy.py",
        "tests/test_webstudy.py",
        "web/src/WorkshopHistory.tsx",
        "research/validation/workshop-history.json",
        "research/manuscript/website-study.md",
        "research/validation/website-2026-12-21.md"
      ]
    },
    "BTT-021": {
      "status": "done",
      "depends_on": [
        "BTT-020"
      ],
      "acceptance": "Keep research controls outside Vercel function discovery. Verify local endpoints, the release gate, matching commit, static-only resources and live history before marking a deployment verified.",
      "evidence": [
        "lab_api/main.py",
        "scripts/build_public_demo.py",
        "tests/test_public_release.py",
        "docs/RELEASE_OPERATIONS.md"
      ]
    },
    "BTT-022": {
      "status": "done",
      "depends_on": [
        "BTT-020"
      ],
      "acceptance": "Separate exploratory workshop demonstration per the meeting brief. Four fresh independent teams A-D, same starter, equal coding budgets, two-hour window, halfway waitlist. Verify isolated execution, private provider access, cost ceiling, saving and replay before any approved inference. Retain timestamped visible exchanges, snapshots, checks, failures, screenshots and descriptive charts privately. Exclude from pilot and confirmatory evidence.",
      "evidence": [
        "research/protocol/website-v1.md",
        "research/validation/meeting-path.md",
        "research/manuscript/website-study.md",
        "research/manuscript/power.md",
        "research/opportunities.md",
        "engine/meeting.py",
        "providers/workshop.py",
        "scripts/meeting_run.py",
        "scripts/meeting_blind.py",
        "web/scripts/meeting-grade.mjs",
        "scripts/meeting_audit.py",
        "scripts/meeting_analysis.py",
        "scripts/meeting_replay.py",
        "tests/test_meeting_run.py"
      ]
    }
  },
  "automation_status": {
    "schedule": "hourly",
    "timezone": "Asia/Kolkata",
    "enabled_confirmed": false,
    "first_scheduled_run_verified": true,
    "environment": "inherited; runtime details were not returned at creation",
    "last_check": "2026-12-21",
    "observed_status": "paused",
    "detail": "Prompt updated and read back on 21 December for the four-team website study. The hosted task remains paused. No scheduled activity is assumed."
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
  ],
  "active_protocol": "web-team.1.1-dev"
}
```
<!-- btt-state:end -->

## Current experiment • web-team.1.1-dev • 21 December 2026

Each matched brief has four departments in two settings. **A** starts work
immediately, **B** can chat about a subject of its choosing outside work or
pass without posting, **C** chats casually about
receiving feedback and **D** discusses the same feedback question formally.
After eight coding turns the team saves its first build. Every agent now gets
all four new requirements, or each receives a different one. They have eight
more work turns to adapt the app. Every role can read its team's code and board.
The role owner decides whether to apply a suggestion.

The [study plan](research/protocol/website-v1.md) specifies the primary test,
sample, limits, access boundaries and schedule. The primary paired comparison is
the C minus D gap on new workflow pass rates under split instructions minus
the same gap under shared instructions. Six proposed briefs give **48 builds**
in the feasibility pilot. Only the separate development fixture has been
rehearsed using scripted responses. The [validation record](research/validation/website-2026-12-21.md)
covers replay and verification. Open **History → Workshop waitlist → Project history**
or **Websites → Project history**. See the [working manuscript](research/manuscript/website-study.md).

## Earlier development diagnostic • evidence board

The following sections preserve separate supplier designs. Do not reuse their
arm identifiers, sample sizes, prompts or outcomes in the active website study.


**When a teammate gives advice, does informal discussion before work change
how effectively a team uses private evidence compared with a formal exchange
on the same topic?** The [working manuscript](research/manuscript/README.md)
presents the candidate test. See the [run record](research/validation/board-2026-12-15.md)
for commands, department definitions, caveats, verified software outcomes and
release checks. This diagnostic deliberately removes search and feasibility
as explanations. Its usefulness for the full study remains subject to review.

In board-diagnostic.0.2.1, all five preparations use the same workboard. A single
private cost reverses the optimum between two legal plans. The coordinator and
a scripted advisor are distinct from the owner of that fact. Cross each version
with endorsements of X, Y or neither, reusing private choices before any advice.
Each matched block contains 30 related decisions. Compare C and E on accuracy
balanced over helpful and misleading advice. Analyze neutral advice, harm,
corrections and exact evidence transmission separately. D changes transcript
attribution. With stateless calls it cannot identify a retained experience of
participation. Do not pool this diagnostic with the six-case proposal below.

The software tests establish message constraints and decision-rule behavior
on selected synthetic cases. They establish no effect of small talk on a model.
The precision and one-question analysis commitments precede generation of their
respective new panels. The alternative scale analysis on panel two is post-hoc.
These are development seeds only. Use new, immutable manifests for a model pilot.

## Original six-case proposal for comparison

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
D was intended as an exposure-plus-comprehension control. A stateless
implementation retaining only the source label cannot identify participation.
Neither comparison isolates emotional warmth. Vignettes concern fictional work experiences, uncertainty,
questioning and collaboration preferences. Do not script the expected benefit.
No arbitrary energy, mood or relationship bonuses. No Instagram accounts or real
purchasing. LLM mental states are not measured.

Each team completes six cases. Per proposed case: eight intervention calls in
B/C/D/E, four private initial proposals, twelve formal work turns and one final
coordinator decision. A has no extra intervention calls. Use bounded deterministic
history and preserve equal information access. Explicitly separate invalid model
answers from infrastructure failures; v2 may not obtain unlimited retries for bad
answers. Keep v1 behavior versioned for reproduction.

## Measurement and analysis for the original six-case proposal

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

## Historical supplier architecture and remaining limitations

The project includes a FastAPI server (`lab_api/`), domain and scheduler (`engine/`), REST
adapters (`providers/`), SQLite event ledger (`storage/`), React/TypeScript/Vite
frontend (`web/`) and scripts/tests. It has **three arms** and
`supplier_selection_v1`, not the proposed five-arm allocation study. A standalone
[procurement v2 core](docs/PROCUREMENT_V2.md) now implements generated cases, private
role views and independently checked exact scoring. Its 1,000 audited fixtures are
software tests, not pilot data. It is not yet connected to the API or study runner.
Legacy small talk selects catalog utterances. The separate board controller
provides reciprocal, formal and attributed-transcript prompts, strict parsing
and a paired estimator. Live runner integration, durable attempt accounting,
raw-to-score replay and the full original six-case schedule remain unverified. Prototype difficulty needs baseline calibration; per-role
relevance witnesses are not an exhaustive process-metric denominator.
Preserve legacy replay and study implementation hashes. Add v2 rather than silently
relabeling old runs. Do not rebuild the frontend or move working directories.

Baseline verification: 67 backend tests, 1 frontend framing test and production
build pass at the recorded SHA. See evidence for the runtime proxy accommodation
and existing build/deprecation warnings. No benchmark effect or publication claim
follows from these software checks.

## Development sequence and acceptance

The website roadmap covers BTT-018 through BTT-020. Start with the concrete next
action in the state block. Prioritize the six website contracts and evaluator,
safe execution, validated tracing, cost controls and replay. Check closest
methods and licenses before piloting. Keep the interactive exercise separate
from recorded experiments. The supplier allocation core remains reusable
for a possible later transfer study. Do not extend its superseded schedule.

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

The historical supplier main-study estimate (264–550M tokens, $100–300 research API spend,
45–75 researcher hours) is a planning assumption, **not a measured budget or spend
authorization**. Recalculate from pilot using the chosen models, actual prompt
sizes, attempted requests and current prices. Development-model billing is separate.
All runtimes must enforce study/global caps and checkpoint on depletion.

## Paper and opportunities

Target [CHI 2027 Posters](https://chi2027.acm.org/authors/posters/) on
21 January 2027 for a discussion of human oversight of AI development teams.
Prioritize a credible interactive prototype if evidence is incomplete.
[ICSE 2028](https://conf.researchr.org/track/icse-2028/icse-2028-papers) is
the proposed full-paper venue, with June 2027 submissions. Read the
[opportunity tracker](research/opportunities.md) and
[related work](research/literature/closest-work.md). Keep the
[earlier manuscript](research/manuscript/README.md) separate and retain
its evidence map. No novelty or presentation claim without appropriate evidence.

## Human decisions that remain

Durable secret provisioning is the immediate operations blocker for future hosted
live calls; it does not block development. Before pilot/freeze, confirm supervisor
agreement on construct/control wording, ethics and data licenses, meaningful effect,
publication fit and spending. Before main data collection, approve preregistration
and sample size. Before submission, all authors review the paper and obligations.

