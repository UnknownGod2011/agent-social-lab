# Research and development team operating model

## Authority and shared objective

Tanush owns the project; Tanush and Dr. Gao are responsible for the science and
paper. The lead agent coordinates execution within the user's authorization.
Ordinary engineering and evidence gathering proceed autonomously. Research claims
require evidence; a new direction needs a documented comparison to the current
question and does not erase completed results. A frozen protocol gets a prospective
amendment, not an unrecorded edit after results are known.

The aim is a useful scientific contribution with reliable code, not a favorable
treatment effect or a high self-assigned quality score. A well-powered null result,
failure mechanism or boundary condition can be meaningful. A weak task, bad control
or unclear construct cannot be repaired by a polished interface.

## Roles and boundaries

| Role | Owns | Deliverables | Boundary |
| --- | --- | --- | --- |
| Lead / integrator | GOAL state, task priority, branch/PR, deployment and communication | Task briefs, merged verified work, exact handoff, concise milestone reports | Only role that changes shared task state or merges; does not self-certify scientific novelty |
| Research and methods | Closest-work matrix, construct definitions, hypotheses, power and annotation protocol | Primary-source evidence, operational definitions, analysis specification, explicit unresolved assumptions | No fabricated citations or results; no unilateral post-freeze changes |
| Implementation | Assigned engine/provider/storage/frontend files | Minimal maintainable code, focused regression tests, reproducible commands | Does not edit another worker's files, invoke real models without cap, or change unrelated UI |
| Independent reviewer / reproducibility | A different worker's implementation and evidence | Reproducible defect reports, raw-to-score checks, unresolved-risk assessment | Does not approve solely from a report; inspects code and reproduces material checks |

At most three delegated workers run alongside the lead, subject to actual runtime
capacity. Use fewer when work is sequential. Reviewers should not review only their
own implementation. If an independent slot is unavailable, serialize cross-review
between workers and have the lead inspect the integration. An automated review is
not equivalent to external scientific peer review.

## Assignment contract

Before delegation the lead supplies: task ID; research/engineering reason; exact
base SHA; input files and verified references; allowed output files; acceptance
checks; assumptions and constraints; budget/time limit; dependencies; and the
required return format. Workers acknowledge scope and report collisions before
editing. Keys, private credential files and unrelated user data are out of scope.

Prefer disjoint ownership within one active PR. If work genuinely overlaps, use
separate branches/worktrees and let the lead merge sequentially. Never let two
workers modify the same file concurrently. A worker may propose an adjacent fix,
but must hand it to the current owner rather than silently expanding scope.
Subdelegation requires the lead to allocate a concurrency slot and file boundary.

## Communication and evidence

Each report contains `task_id`, `base_sha`, owned files, findings, evidence paths,
commands and exit results, known limitations and exact next action. Report a new
blocking defect immediately. Otherwise batch related findings. Distinguish observed
facts, interpretations, proposals and unknowns. Cite a specific source for technical
or scientific claims; record publication/version/date and the supported claim.

The lead checks reports against files, test output and remote GitHub state. A
claimed test pass needs an actual executed check. A claimed merge/deploy needs the
remote receipt and matching commit. Unknown outcomes require readback. Shared
knowledge lives in the repository; conversation history is supplementary.

## Review and conflict resolution

Use severity based on impact: a leak, invalid scoring, hidden fallback, broken
checkpoint, quota bypass or unsupported empirical claim blocks release. Cosmetic
preferences do not. A defect report identifies the file/function, the failing
scenario, expected versus observed behavior and the smallest justified remedy.

When workers disagree, compare the code/specification and reproduce a minimal
case. For methodology, compare primary literature and the causal question. The
lead records the decision and rationale; unresolved substantive scientific issues
go to the researchers while independent tasks continue. Majority vote or repeated
LLM confidence is not evidence. Do not change tests to disguise a defect.

## Gates from proposal to paper

1. **Baseline:** inspect real implementation and reproduce tests at a pinned SHA.
2. **Task:** independent exact evaluator, no private-data leakage, meaningful
   difficulty range and disjoint development/pilot/confirmatory cases.
3. **Treatment:** construct validity, equal formal work, dose and fidelity logs,
   no current-task facts in pre-task conversation, controls interpreted honestly.
4. **Measurement:** deterministic outcome scoring; validated behavioral codebook;
   manual audit of interpretive labels; stable IDs and observable evidence only.
5. **Pilot:** uncertainty, errors, costs and variance; no selection for a positive
   treatment effect. Freeze final sample, prompts, settings and exclusions next.
6. **Confirmatory data:** registered protocol, immutable manifests, separate model
   cohorts, failures retained, no optional stopping or model substitution.
7. **Analysis:** paired team/block unit, prespecified contrasts and multiplicity,
   confidence intervals, sensitivity and independent raw-to-figure recomputation.
8. **Paper:** verified novelty and citations, claim-to-artifact mapping, appropriate
   scope, limitations, AI-use disclosure and coauthor-controlled submission.

## Stable delivery and monitoring

Run focused tests during development and required CI for each proposed merge.
Public builds must contain only read-only assets and explicitly labeled demo data;
they must not include the private FastAPI research controls or provider credentials.
Validate a deployment's matching SHA, HTTP reachability, asset loading and essential
replay paths. Keep the last working deployment until the new candidate is verified.
If a release fails, stop promotion, preserve evidence and revert the offending
change without discarding research data. Do not bypass deployment checks.

Track run failures, invalid outputs, provider attempts, model drift, data lineage,
budget consumption and protocol deviations. Distinguish software monitoring from
scientific outcomes. Provider errors are not evidence that a treatment is bad;
failed model decisions are not silently replaced by successful retries in v2.

## Continuity and notification

The hourly lead acquires the repository lease, reads the current PR/CI and executes
the next unblocked task. Its checkpoint contains enough information for a fresh
run to continue without shared memory. Task statuses cannot advance without the
required evidence. No idle filler commits, repeated literature summaries or daily
reinitialization. Keep the original plan archive unchanged and update this system
only to solve a demonstrated coordination problem.

The user requested email only for important milestones or blockers, using the
recipient recorded in the private automation configuration. Do not publish that
contact unnecessarily. Deduplicate notifications in the checkpoint. Continue
independent work while awaiting a response. Do not contact collaborators or submit
work externally without specific authorization.
