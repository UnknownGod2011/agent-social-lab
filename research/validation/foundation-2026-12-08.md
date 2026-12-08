# BTT-000: provider and development foundation

Baseline: `06ef2a819d9a29bd89361c5528816ace67d8aba6`.
This is engineering validation, not research evidence of a small-talk effect.

## Implemented and reviewed

- Project-aware Gemini credentials: explicit environment manifest, shared quota
  scopes for same-project keys, model dimensions where unambiguous, conservative
  fallback scopes, bounded server-informed waits and Pacific daily reset.
- Permanent failure classification and an operator health epoch for repaired
  credentials/billing/access; timed quotas survive an epoch change.
- Scheduler eligibility before attempt/reservation, at most four attempts per
  logical turn, durable pool state on run events and restart restoration.
- No silent model/provider/mock substitution. Legacy v1 invalid-answer behavior
  and frozen implementation checks are preserved; v2 will state its own policy.
- GitHub-only GOAL state, acceptance/dependency/evidence validation, worker lease
  rules, disjoint team ownership, independent review and exact continuation steps.
- CI and static-only Vercel artifact build: tests before output, isolated mock
  recording, no configured provider health, stale-recording removal, unindexed
  recording rejection, symlink rejection and credential/private-file scan.

The Gemini implementer reviewed scheduler changes. The scheduler implementer
reviewed the pool and public release/worker contract. Root integrated and reran
checks. Material findings fixed during review: canonical quota-model mismatch,
permanent-block recovery, nonfinite historic retry delay, redirect handling,
state/lease reads from different revisions, invalid priority order, stale public
recordings and symlink scan/copy mismatch. Review was automated code review, not
external scientific peer review.

## Verification record

Baseline: 67 Python tests, one frontend framing test and frontend build passed;
details are in `baseline-2026-12-08.md`.

The provider/scheduler-only integrated checkpoint passed 156 Python tests. The
first release checkpoint passed 162, the frontend test and production public
build, generating a 522-file static artifact. Further concrete review findings
added regression checks. Final gate results are recorded below once completed.

An intermediate build correctly failed its new mock-only catalog gate because
the verifier initially assumed study summaries nested their provider field under
`config`. The actual study index has a top-level `provider`; the verifier was
corrected to respect that existing schema. That candidate was not deployed.

Existing warnings remain: Starlette's httpx TestClient deprecation and the large
Room3D frontend chunk. The managed development environment also emits an npm
proxy-configuration warning. These are not failed tests or confirmed study defects.

## Live smoke checks

See `provider-smoke-2026-12-08.json` for all sanitized attempts, including failures.
Nine catalog reads succeeded. Fourteen bounded generation attempts produced ten
successful responses across DeepSeek and all eight Gemini credentials. The
successful responses total 958 reported tokens and an estimated USD 0.0006731.
Failed-call usage/charges are unknown; this sum is not an invoice or full spend cap.
Some calls required retries. Catalog visibility and one successful answer do not
establish sustained quota, a success rate, or experiment validity.

Initial calls used the exact baseline adapter. Gemini labels 01, 05 and 06 were
also exercised through the updated adapter. No credential values or real project
numbers are stored in this evidence. Credentials remain session-local and are
not available to future workers by assumption.

## Operational limits

The private research service is single-process. Pool state recorded by runs
survives database recovery; standalone preflight state is process-local until
persisted by a run. Multiple separate servers need a future shared coordinator.
Uncertain requests retain conservative accounting; exactly-once external billing
is not claimed.

The Vercel artifact is prepared locally. Existing Git integration, dashboard
overrides, preview verification and promotion remain unverified without access
to the user's signed-in project. No matching deployment receipt has been observed.
Hosted automated model calls remain disabled pending durable secret injection
and a recorded total cap. Development/research can continue independently.

## Final gate

Final local command: `.venv/bin/python scripts/build_public_release.py`.

- 169 Python tests passed in 32.33 seconds, with one existing deprecation warning.
- One frontend framing test passed.
- TypeScript/public Vite build and mock replay generation passed.
- Static validation produced 522 files and no functions or private research API.
- Independent focused release/state checks: 24 passed in 0.05 seconds.
- `git diff --check` passed; all changed files were scanned against the supplied
  credential values with no matches.

GitHub [Research CI run 48072822238](https://github.com/UnknownGod2011/agent-social-lab/actions/runs/48072822238)
completed successfully on source commit `875d907c5384dfa2afc4bdf34bdd53c04475cb98`.
Its job logs independently confirm 169 tests and the validated 522-file static
artifact. GitGuardian passed; CodeRabbit was skipped and is not claimed as a review.
[PR #2](https://github.com/UnknownGod2011/agent-social-lab/pull/2) merged as
`d07d5ecfa9268629966ee29f85d7bcfae18fc177` after all checks completed.

The hourly ChatGPT development task was created and returned enabled/active, with
the user's Asia/Kolkata timezone. Its first scheduled execution is not yet observed.
The saved environment selection is inherited; detailed runtime information was
not returned. Each worker must verify available execution/GitHub capabilities,
read current state, and report only actual completed checks.

The persistent work branch is `research/btt-work`. BTT-003 is the next task; early
manuscript work is prioritized after BTT-002 source verification. Durable live
secrets and Vercel integration remain separately unverified.
