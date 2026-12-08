# Hourly development contract

The hosted ChatGPT task runs development. GitHub Actions runs verification. Neither
is a claim that the full scientific experiment is already running. Repository state
is durable; a chat workspace and its local credentials may be temporary.

## Every run

1. Fetch main's SHA, `GOAL.md` and `AGENTS.md`. Verify automation is enabled on main
   and the repository is `UnknownGod2011/agent-social-lab`. Main identifies the active
   work branch; it is not a current lock record for unmerged work. Fetch that branch's
   exact SHA, then read its `GOAL.md` **at that SHA**, including its lease and active PR.
   The leased branch state is authoritative for work in progress. Do not combine a
   lease read from main with a newer work-branch SHA.
2. Validate that exact state. If another nonexpired lease exists, exit. Otherwise
   claim the branch with an expected-SHA ref update using the **same SHA whose state
   was read**. Record a unique run ID and lease expiry 60 minutes ahead. After any
   rejected update, reread both the branch SHA and its state before deciding again.
   Never overwrite another lease using a freshly fetched SHA and stale state.
   Renew before expiry when necessary.
3. Verify the previous checkpoint and CI. Reconcile a stale lease by reading its
   branch/PR; preserve completed code. Do not replay or duplicate a finished task.
4. Choose the first unblocked task in the recorded priority order. Spend at most
   45 minutes on a coherent implementation or research deliverable, then checkpoint.
   Consult official docs for technical behavior and primary papers for scientific
   claims. A source needs an exact URL/DOI, verification date and supporting claim.
5. Implement and run focused tests. Before merge run the required CI, including
   state validation. Ask an independent reviewer to inspect consequential code.
6. Commit changes on the active task branch, create/update the PR, and record exact
   commands, results, evidence paths, limitations and the next action in GOAL.
   Ordinary engineering changes may merge after green CI and review within the
   user's ongoing authorization. Do not override branch protection or failed checks.
   Substantive protocol decisions remain proposed until the researcher review gate.
7. Release the lease in the same checkpoint as the result. Send a brief update only
   for a meaningful milestone or a new blocker requiring the user. Never repeat the
   same unresolved blocker hourly. If no useful work is possible, exit quietly.

## Hard boundaries

- No API keys in the task prompt or repository; use runtime secret injection.
- No live inference unless its credential, study purpose and total spending cap are
  recorded and available in that runtime. This first setup permits only tiny manual
  validation calls in the active session; automated live calls remain disabled.
- No full cohort before calibration, pilot, power analysis and protocol freeze.
- No automatic retry of a `provider_blocked` study: identify the cause and preserve
  its attempt budget. A model-generated bad answer is data, not a network error.
- Do not change a registered study's implementation hash or model to resume it.
- Frozen protocols and raw data are immutable. Proposed changes need an amendment.
- No publishing/submitting manuscripts, sending collaborator messages, changing
  billing, granting access or exposing data without the specific authorization.
- If tools cannot execute code/tests or write GitHub, record the missing capability
  and do independent verified research; never mark unexecuted checks as passed.

## Record format

The JSON block in GOAL is the only machine state. It includes task statuses,
dependencies, evidence, active branch/PR, lease, blockers, budget and exact next
action. Detailed run evidence may live under `research/validation/`; bulk API data
belongs in durable artifacts outside Git. Link evidence from the state, rather than
maintaining a second task list in another file.

On a timeout, assume unacknowledged remote writes may have succeeded: read the
branch/PR first. On a network failure, use bounded backoff and then checkpoint. On
conflicts, rebase/merge within the branch and rerun relevant tests. Do not force-push
main. Do not silently expand the task, model budget or data-collection plan.

After foundation setup, `research/btt-work` is the persistent working branch, with
one open task PR at a time. Before claiming an unleased branch, reconcile a prior
merged PR. If its tip is an ancestor of main, fast-forward it to main with the same
expected-SHA rule, then reread state. If it has unmerged commits, preserve them and
inspect the existing PR. Do not create an alternative branch to bypass a lease.
Open the next PR only after the previous one is merged or explicitly closed with
its work preserved. A merged PR is evidence to reconcile task status, not permission
to rerun its completed task. Keep this branch rather than automatically deleting it.
