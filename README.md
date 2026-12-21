# Beyond Task Talk Lab

**Current project — [the four-department website study](research/protocol/website-v1.md).**
Does small talk before coding change how well teams handle a new feature when
each developer gets only part of the requirements? The new protocol compares
work only, optional office chat with no prescribed topic, informal feedback chat and formal feedback discussion.
Private reflection is absent from this version. The older supplier studies,
message histories and arm labels remain available for reproducibility.

[GOAL.md](GOAL.md) has the current task and release status. This is an offline
development milestone. No model results, remote team repositories or Vercel
deployments are implied.

## Try the website study

Open **Websites** in the built lab or append `#websites`. Compare who sees a
change in Split versus Shared mode. Select a developer, post a requirement
and switch teams to see the separate boards. This manual exercise uses public
example cards and never runs a model. The legacy controls still run the
[older protocol](docs/RESEARCH_PROTOCOL.md).

Open **History → Workshop waitlist → Project history** or **Websites → Project history**.
Choose a department, information setting and stage. The 21 December rehearsal
shows the public script markers and edited files, with a downloadable record.
The reference browser checks are separate from agent scores. See the [current
paper draft](research/manuscript/website-study.md) for the analysis plan.

From the repo root with Git, Node and the locked dependencies installed, use
fresh output paths. The portable walkthrough also works as a local HTML file.

```sh
node web/scripts/export-evidence.mjs websites.html --websites
python scripts/website_lab.py plan --pilot
python scripts/website_lab.py init --pilot --out data/pilot-draft
python scripts/audit_webstudy.py data/pilot-draft
python scripts/website_lab.py rehearse --out data/workshop
python scripts/audit_webstudy.py data/workshop
python scripts/audit_webstudy.py data/workshop --history
```

The pilot command prepares 48 **empty** same-commit repositories. The separate
workshop rehearsal uses authored source files to exercise eight slots and save
three commits per repo. The audit checks assignments, stored traces and Git
objects without running submitted applications. Keep all controller data private.
A directory is not a sandbox. Do not point the trusted browser harness at model
output. See the [verification record](research/validation/website-2026-12-15.md)
and [publication plan](research/opportunities.md).

## Previous research

The new [procurement v2 task core](docs/PROCUREMENT_V2.md) is available separately: four private role views, six-lot allocations, and exact independently checked scoring. It is not yet connected to the live study UI or scheduler. The [publication tracker](research/opportunities.md) and [closest-work matrix](research/literature/closest-work.md) distinguish verified sources from remaining research decisions.

## Explore the evidence test

Open **Evidence** in the rebuilt lab or append `#evidence` to the local URL.
Change just one private fact, compare votes with cost differences, and see
whether a recommendation still makes sense. Pick a plan to unlock the one-question
exercise. Choose Logistics, first version, then ask Finance. All examples are
synthetic and stay on the page. The live study registry remains on v1.

The [working manuscript](research/manuscript/README.md) links the software
findings to [three disjoint panels and their reproduction commands](research/validation/board-2026-12-15.md).
The five-condition controller is a standalone development diagnostic. Its
scripted runs are software checks. There are no model results for this study.

With locked dependencies installed, build a portable single-page exercise
and rehearse the protocol without model calls. The exporter requires a fresh
output path and does not publish anything.

```sh
node web/scripts/export-evidence.mjs evidence.html
python scripts/rehearse_board.py --index 3 --policy signed
```

## Hosted review build

Open the [Vercel demo](https://beyond-task-talk-lab-preview.vercel.app) to watch a synthetic run, scrub the actual event ledger, inspect supplier scorecards, compare decisions, and download study data. Live runs and study registration use the private app described below. The [earlier study plan](docs/NEXT_STUDY.md) covers the historical transcript control.

The new repository-root `vercel.json` prepares a tested, static-only GitHub build. It runs the backend tests, frontend test/build, generates explicitly mock replay data, checks for private material, and emits Vercel Build Output API assets. It publishes no research API or live database. See [release operations](docs/RELEASE_OPERATIONS.md) for setup, verification, and the connection status. The lab is connected to GitHub. Verify the source revision, zero functions and the live preview after each release.

With locked dependencies installed, build the candidate without deploying:

```sh
.venv/bin/python scripts/build_public_release.py
```

The older PowerShell `scripts/deploy_preview.ps1` remains available for manual preview deployment; it is not the new tested GitHub build path.

## Run locally

Requirements: Windows PowerShell, Python 3.12 (`py -3.12`), and Node.js 20.19+ or 22.12+. From the project folder:

```powershell
.\start.ps1 -Install
```

Open **[http://127.0.0.1:8000](http://127.0.0.1:8000)**. The command installs the Python environment, installs/builds the frontend, and serves everything from one local address. Later starts use:

```powershell
.\start.ps1
```

Mock mode works offline after dependency installation. SQLite stores the record in `data/lab.sqlite3`. Keep the server running with one Uvicorn worker. Ctrl+C stops it.

![Desktop research console replaying a recorded break](output/playwright/research-break.png)

The creatures blink and breathe between actions. Location changes, work activity, speech, expressions and sleep follow recorded engine state. See the [desktop study registry](output/playwright/study-registry.png) and [mobile registry](output/playwright/study-mobile.png).

For manual setup on another platform, create a Python 3.11+ virtual environment, install `requirements.txt`, run `npm --prefix web install` and `npm --prefix web run build`, then start `python -m uvicorn lab_api.main:app --host 127.0.0.1 --port 8000` from the repository root. Python needs IANA timezone data, supplied by the `tzdata` dependency.

For older registered studies, resume from the original checkout. Moving the private server changes the implementation hash. The local HTTP routes still start with `/api/`.

## Observation deck

Use the sidebar to open Lab, Compare, History or Studies. Lab shares a replay cursor between the full-frame floor plan, orbitable 3D room, crew inspector, time series, transcripts and event notebook. Drag a character to give it a short walk. It returns to its recorded station. History can clear and restore the visible list per browser. Private researchers can create a fresh run from an earlier configuration. [Renderer architecture and verification](docs/OBSERVATION_DECK.md).

## Run a registered study

Open **[Studies](http://127.0.0.1:8000/#studies)**. Register a provider, a model, distinct case seeds, days, work rounds, memory policy and budgets. Registration atomically allocates all A/B/C blocks. Open a block to start it. Goals lets you inspect the scorecards from each role's perspective, and the communication network links a message or cooperation use to its recorded event. Compare shows points, coverage, tokens, timing and costs. The mock provider gives a deterministic reference policy. Live cohorts record the actual model's actions and may include low or zero scores.

Open a study's JSON to obtain its full ID. For batch execution or archival:

```powershell
.\.venv\Scripts\python.exe scripts/study_packet.py run STUDY_ID
.\.venv\Scripts\python.exe scripts/study_packet.py export STUDY_ID evidence.zip
.\.venv\Scripts\python.exe scripts/study_packet.py verify evidence.zip
```

For a registered live study, append `--live` to the **run** command. The sequential runner follows existing allocations and stops at an unresolved or terminal incomplete block. The packet includes the manifest, frozen configuration, private evaluator casebooks, event logs, and case-level CSV. Verification uses Python's standard library and can run on a separate computer without the application or provider credentials.

## Try the original task-board environment

1. In Experiment, select the task board and Mock, then create and start a fresh run. Departments A and C begin with identical task-state hashes and four matched roles.
2. Open Goals to inspect the 12 objective requirements and their dependencies. The mock policy makes a dependency mistake, submits an incomplete artifact, receives a correction, and performs an accurate handoff. Both departments use the same work policy; C is not programmed to win.
3. Open Conversations. A exchanges work information; C additionally has bounded safe non-task dialogue during scheduled breaks. Optional B writes private non-task notes with the same number of extra call opportunities.
4. Pause/resume, advance one virtual day, or stop. An in-flight model request finishes at a safe recorded boundary. Stop and budget exhaustion are terminal; clone to start again.
5. Open Metrics and Compare for objective completion, cooperation evidence, calls, tokens, costs, and run comparisons. Replay reconstructs any recorded event without changing the live run.
6. Export complete JSONL events, CSV messages, CSV metrics, or the versioned configuration JSON. Reset demo creates a fresh mock run and preserves previous records.

Experiment settings create a new immutable configuration. Change role prompts, seed, provider/model, days, schedules, optional B, and budgets before creating that run. Cloning preserves settings; repeated identical mock seeds are not independent research replications.

## Gemini and optional live providers

DeepSeek uses the server's `DEEPSEEK_API_KEY` and the official endpoint. Select `deepseek-flash` or `deepseek-v4-pro`. The adapter requests bounded JSON output with thinking disabled, validates actions server-side, accounts for cache hits and records the model fingerprint when returned. The cost cap uses a frozen peak-price table. Preflight checks model visibility. Adding `--generate` to this command sends one bounded paid request.

```powershell
.\.venv\Scripts\python.exe scripts/check_provider.py --provider deepseek
```

Keys stay in a server-side `.env` file, which is ignored by Git. Do not put credentials in `web/`, `VITE_` variables, prompts, screenshots, or exported research configuration. `.env.example` lists supported settings; copy it only if an existing `.env` does not already contain your configuration.

```dotenv
GEMINI_API_KEYS=your_first_key,your_second_key
GEMINI_MODEL=gemini-3.5-flash-lite
LAB_DB=data/lab.sqlite3
```

Restart the server after changing `.env`. Select Gemini and an available model when creating a run. The provider check lists sanitized credential IDs and model availability; it never returns keys. A safe command-line preflight is:

```powershell
.\.venv\Scripts\python.exe scripts/check_provider.py
```

Adding `--generate` makes one bounded real generation request. A successful preflight alone does not prove generation or a full experiment works. See [the final handoff](docs/FINAL_HANDOFF.md) for the exact live verification achieved in this checkout.

For numbered keys from different projects, use `GEMINI_CREDENTIALS_JSON` and `GEMINI_API_KEY_1`, `GEMINI_API_KEY_2`, and so on as documented in [provider operations](docs/PROVIDER_OPERATIONS.md). The pool respects project/model scopes, server retry instructions and Pacific daily reset. Unknown project ownership remains conservatively shared. **Multiple keys do not multiply a project's quota.** Scoped cooldowns survive recorded run recovery; pure waits do not spend a request attempt. Errors pause/block the live run honestly; live runs never silently become mock runs.

Token costs are paid-equivalent estimates from configured rates, not proof that Google charged your account. The app cannot certify a key's billing tier. Provider-reported actual charges remain unavailable when the provider does not supply them. Every request attempt, including retries, consumes call allowance; uncertain requests retain their conservative reservation.

The optional OpenAI-compatible adapter uses `OPENAI_API_KEY`, `OPENAI_BASE_URL`, and explicit input/output rates from `.env`. It requires admin paid-call confirmation. Do not treat adapter unit tests as successful live acceptance for an unconfigured endpoint.

New run configurations freeze server-resolved token prices and the complete shared role prompts. `requirements.lock.txt` records the exact tested Python dependency versions; `requirements.txt` contains the small direct dependency list.

## Scheduling and persistence

Virtual mode runs the finite day schedule quickly: wake → planning → work → break → work → evaluation → sleep. The same board and episodic memories persist across days. Sleep stores memory; it does not train or update model weights.

Calendar mode stores an IANA timezone, local wake time, next UTC deadline, cursor, and day claims. The local server must remain running; this app cannot wake a sleeping or powered-off computer. After downtime it handles one overdue day, not an unbounded catch-up burst. Use virtual mode for reproducible accelerated experiments.

## Verification and maintenance

```powershell
.\.venv\Scripts\python.exe -m pytest -q
npm --prefix web run build
```

The backend tests exercise transitions, machine checks, condition isolation, safe dialogue, private memory, matching hashes, deterministic mock behavior, replay/snapshots, metrics, budget caps, scheduling, API exports, and provider failure handling. Browser layout and interaction checks are described separately in the final handoff. Tests use temporary databases and mocked HTTP where appropriate.

For frontend development, start the backend on port 8000, then run `npm --prefix web run dev` in a second terminal. Vite serves port 5173 and proxies `/api` to the backend.

| Area | Location |
| --- | --- |
| Types, rules, event reducer, scheduler, metrics, probe extension | `engine/` |
| Offline policy and live HTTP adapters | `providers/` |
| SQLite events, snapshots, messages, run settings | `storage/` |
| FastAPI controls, SSE, queries, exports | `lab_api/` |
| React console and original SVG office | `web/` |
| Automated checks | `tests/` |
| Authoritative task state and acceptance gates | [GOAL.md](GOAL.md) |
| Autonomous worker and team responsibilities | [worker contract](research/automation/WORKER.md), [team model](research/automation/TEAM.md) |
| Provider reliability and public releases | [provider operations](docs/PROVIDER_OPERATIONS.md), [release operations](docs/RELEASE_OPERATIONS.md) |
| Architecture and message flow | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| Scientific controls and limitations | [docs/EXPERIMENT_DESIGN.md](docs/EXPERIMENT_DESIGN.md) |
| Inspected research sources | [docs/RESEARCH_REFERENCES.md](docs/RESEARCH_REFERENCES.md) |
| Exact verification and remaining work | [docs/FINAL_HANDOFF.md](docs/FINAL_HANDOFF.md) |

The research runtime is a single-researcher loopback service. Public multi-user hosting and provider-backed isolation probes remain future work. Hosted development automation follows the repository worker contract and is separate from the private experiment runtime. Historical handoffs describe the verification achieved at their own revisions; current status is in GOAL.
