# Private exploratory workshop · engineering record

This path serves one supervised, local demonstration of the workshop task. An
approved meeting session does not authorize additional runs. It does not
change website-v1, the automated budget, the public replay or the pilot sample.
The procedures below inspect existing evidence or exercise authored fixtures.
There is no public run button.

## Generation and records

- [Development snapshot](https://github.com/UnknownGod2011/agent-social-lab/tree/eae9bcc59ef278317d684484003f3ee9a8e266df)
  defines the role views and budgets. `engine/meeting.py` adapts the original
  controller. It filters to the four split workshop cells, reuses their prompt
  and action checks, and gives UI control of CSS and rendering. The controller
  concatenates the view and application scripts in a fixed order. The same
  starter and external test contract apply. QA source stays out of the page.
- The role view contains only the team's accepted preparation messages, current
  files and chronological public notes. A target is a public addressee. The
  protocol has no reply IDs. The identifier of the recipient is insufficient
  evidence of which message a person answered. A private pass consumes a turn.
- `scripts/meeting_run.py` receives the transport from the private controller.
  Four lanes use the same release times and 8 coding turns per half, ending
  early when the slots are consumed. Count the gap from sealing to release
  separately from provider latency. A finish other than stop preserves the
  response but cannot update code or the public transcript.
- `providers/workshop.py` sends only the fixed DeepSeek endpoint one JSON request
  per reserved slot. The model is deepseek-flash, thinking disabled, temperature
  zero, no streaming, retries or fallback. The build prompt asks for three fields.
  The strict validator rejects extra fields even if a reply contains code.
  Check for differential format failures before interpreting a comparison.
- [Peak pricing](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/) on
  21 December 2026 was CNY 2 per million uncached input tokens, 0.04 per million
  cached and 8 per million output. For each of 24 preparation opportunities,
  allow 10,240 input and 120 output. For each of 64 work turns allow 63,232 input
  and 2,500 output. The combined peak reservation is 9,888,256 millionths of
  CNY. Use the byte count of the escaped request plus 2,048 as a conservative
  input guard. This estimate depends on provider framing and tokenization.
  The provider enforces output length. Reservations are never released, even
  if the request times out. Treat any unresolved charge as reserved.
- Store the authorization outside the research checkout. Keep the session on
  a local private drive. The plan records the common clock and cells. Each slot
  has a separate no-remote repository, synced JSONL of reservations, response
  metadata, public turn decisions and snapshots, and a trace with editable
  sources. Commit timestamps are normalized for reproducible Git IDs. Use
  journal UTC times to measure development. API keys never belong in these files.
- A process interruption while waiting can be handled only after the old
  controller has been verified absent. The supervised continuation must match
  the original journal and plan hashes, all 56 completed exchanges and all
  four Git trees. A trailing record, pending attempt, altered file or missing
  request blocks it. It replays memory offline and can dispatch only the 32
  previously unused change turns under the original cutoff. A single exclusive
  midpoint receipt prevents two controllers from dispatching. An interruption
  during the change phase is retained as incomplete. Never use this as a retry.

## Isolation and evidence

The [guest helper](../../web/scripts/grader/guest.py) is for this tested Linux
environment. The older Docker fixture driver remains ineligible for generated
content. A Windows browser tab, a repository, and a WSL distribution by itself
are insufficient boundaries.

The local guest uses WSL2 and the Debian bookworm-slim amd64 OCI layer
`4f533ded413922a274cb1da49863b31e97ccade8007d1238b7644a7534bc3200` from
[the official Debian image artifacts](https://github.com/debuerreotype/docker-debian-artifacts/tree/487d9833dca11a746bb161bf9c7d7277a17c41b3/bookworm/slim/oci).
Windows drive automount, interop and Windows PATH insertion are off in that
distribution. Its signed Debian packages include Chromium headless shell
156.0.8078.159, bubblewrap 0.12.0, fonts-liberation, libseccomp and Python 3.
The verifier checks the normalized guest helper against the checkout and
the guest checks its browser binary hash. A new package revision needs
requalification. The helper creates a fresh cgroup and temporary filesystem
for each job, UID 10001, no capabilities or new privileges, per-job PID,
mount, user, IPC and network namespaces, no external interfaces or route,
restricted system libraries and fonts, no profile reuse or host checkout.
The host communicates over a bounded pipe. The guest checks the actual
renderer PID isolation and nested seccomp filters before accepting a site.
See [Bubblewrap](https://github.com/containers/bubblewrap),
[network namespaces](https://man7.org/linux/man-pages/man7/network_namespaces.7.html)
and [Chromium sandboxing](https://chromium.googlesource.com/chromium/src/+/HEAD/sandbox/linux/README.md).
One CPU, 512 MiB, no swap, 96 PIDs, a 90-second browser deadline and
a 110-second parent timeout apply. Browser contexts block service workers,
external requests and downloads. Only four hashed production assets are
supplied, with a restrictive content policy. A shared WSL kernel remains a
limitation. Do not extend the approval to arbitrary hostile sites or server code.

An initial readiness probe stopped before serving an app. Its original stderr
was discarded, so the precise reason remains unknown. Five further startup
probes succeeded. The revised driver checks identity, rejects unexpected
startup output, checks teardown and records errors. A harmless guest probe
confirmed no external route, host path, VM socket, or pre-existing profile.
The guest also refused an unknown browser hash. Any failed readiness check
remains an infrastructure outage. Never use an unsandboxed fallback.

## Reproducibility

Use the repository locks and strip all provider secrets before these checks.

```powershell
$env:PYTHON_DOTENV_DISABLED='1'
.venv\Scripts\python.exe -m pytest -q -k "meeting or workshop_provider"
node web/scripts/meeting-grade.mjs --verify
```

The second command requires the dedicated local guest. It is intentionally
separate from hosted CI. It verifies authored positive and faulty controls,
clean storage, denied reads and screenshot capture. No private session is
included in a deployment.

For the authorized controller only, call `scripts.meeting_blind.prepare(root)`
after both stages are sealed. It replays the recorded prompts, responses,
checksums and Git blobs without inference. Keep the assignment key outside
the assessment directory. Give the assessor only the sorted opaque directories,
never the condition map or histories. Use `node web/scripts/meeting-grade.mjs
OPAQUE_FOLDER` once for each. Save the independent notes as `review.md`
in the assessment directory. Call `lock(root)` and then `reveal(root)` from
the same Python module. These hashes detect changes after assessment.
A user who can rewrite every local artifact is outside this threat model.

Retain three original checks and the five waitlist workflows individually.
A failed prerequisite can prevent later assertions in the same workflow.
The supplementary upgrade, rebooking, keyboard and layout observations are
reported separately. Never translate an unavailable observation into a zero.

`scripts/meeting_audit.py` compares delivered history to accepted public text
and source, and screens possible conversational problems. Lexical overlap,
questions and negation are review cues. They do not prove relevance, refusal,
contradiction or influence. The offline fixtures are separate engineering
tests. Their execution time relative to a live session must be reported.
Once the review is locked, generate the two local pages with
`python scripts/meeting_report.py ROOT` and `python scripts/meeting_replay.py ROOT`.
Keep the reports private. They contain literal messages and source displayed as
inert text. Never open an untrusted website directly from its source folder.

## Verification on Windows

At the 21 December checkpoint, revision 6f56491 passed 379 Python tests
with the existing Starlette test-client deprecation warning. The framing
test, TypeScript and production Vite build passed with the chunk-size
advisory. The dedicated WSL check passed eight authored cases. These included
clean initial and updated sites, an accessibility fault and five faulty
workshop variants. The assessment supplements the original score with a
same-storage update, rebooking, cancellation after promotion, keyboard and
desktop/mobile observations. A passing markup check cannot establish
accessibility conformance.

Fixture checks deliberately broke a reservation, an assessment, the
controller mapping and a score to confirm rejection. The offline replay was
exercised on authored records for transport, filtering, code diffs, theme,
resizing, and selecting a saved checkpoint. Run
`python -m scripts.meeting_analysis ROOT` after assessment lock and reveal
to export descriptive measurements from the verified session. The CSV uses
fixed categories and counts. The JSON includes exact public text. Keep both
local. The GitHub verification workflow covers the ordinary development
tests and static build. The separate guest test requires the qualified host.

Final live reports, replay and descriptive analysis all verify the controller
and assessment seals. Each revealed grade and capture must match the assigned
sealed packet byte for byte, including missing files. A substituted copy blocks
export. An unfinished live history without assessments is labeled unverified.
Offline fixtures cannot certify a live assessment.

An independent reviewer reproduced a stale-grade display using authored
records. After the fix the reviewer checked an 88-opportunity authored
fixture, including substitutions, missing images and altered messages.
The focused new checks passed, as did the [full verification workflow](https://github.com/UnknownGod2011/agent-social-lab/actions/runs/50767402813).
The matching static preview validated 522 files. These counts describe
engineering checks only. Private participant outputs are excluded from Git.
