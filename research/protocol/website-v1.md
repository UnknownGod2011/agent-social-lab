# Beyond Task Talk • Four teams building the same website

**Study plan • 21 December 2026 • web-team.1.1-dev • Proposed, no model data**

## Decision

Use small web applications for the main task. Keep the question about conversation.
Four developers share one codebase inside each team. Four independent teams receive
the same starter commit and the same initial brief. Halfway through, they get one
change request. The manipulation changes **how they spoke before seeing the project**
and **who receives the change**. Each team may communicate normally while working.

The 15 December decision drops private reflection. A–D below apply only to this
version. The legacy supplier runs, five-condition board diagnostic and archived
[allocation proposal](design-v0.1.md) retain their own labels. Those data cannot
answer the website question. The prior work made distributed evidence measurable.
Here we can also observe whether a shared detail survives implementation, integration
and regression testing. The cost is a noisier outcome and a larger engineering burden.

## Research question

**When a feature request arrives halfway through a website build, does casual
conversation about feedback before work change how well AI teams implement it,
especially when each person receives only part of the request?**

Possible outcomes run in both directions. Informal discussion might invite corrections,
encourage premature agreement or have no meaningful effect. Formal discussion may make
obligations clearer. A gain in both information settings could reflect general coding
performance or context priming. A gap specific to split requirements would motivate
examining handoffs. None of these patterns alone demonstrates trust, empathy or friendship.

### Four departments

| ID | Before the task | What this comparison can tell us |
| --- | --- | --- |
| A · Work only | Start immediately. No warm-up and no private writing. | Practical baseline including the cost of adding conversation. |
| B · Office chat | Two chances each to initiate, reply, switch subjects or pass. No assigned subject. | B versus A estimates the value and cost of offering unstructured social time. |
| C · Casual feedback | Two casual rounds on receiving feedback on something you made. | Focal condition. |
| D · Formal feedback | Two formal rounds on the exact question used by C. | C versus D varies the instructed style at a fixed topic, speaker order and turn cap. |

**21 December amendment.** The [previous development revision](https://github.com/UnknownGod2011/agent-social-lab/tree/e38d2f2a7539095942c036267abeb8c0bb042eb0)
used a fixed hobby question. Use its code for earlier audits. Never pool its B with the new B.
The new version gives B no icebreaker or topic list. Each agent chooses what to say.
A valid `{"pass":true}` consumes one opportunity and enters only the run log.
Nobody has to fill the silence. Public workboard turns start at one in every
department, independent of the number of preparation opportunities. The audit
log retains the chronological sequence, including passes and invalid replies. Blank, malformed or failed responses remain distinct.
Keep all-pass teams. The conversation is self-selected within a scheduled break.
There is no claim of uniform random topics or spontaneous initiation of the break.

B, C and D have four speakers × two turns, capped at 120 output tokens per turn.
Only the style word changes between C and D in the initial instruction. The resulting
messages and token counts can differ. Keep the exchange in that team's later context.
The model first sees the project after the warm-up. No hidden reasoning is requested.
A is cheaper by design. This design cannot isolate a pure extra-compute effect, the
effect of writing privately or a full style-by-topic interaction. Never imply otherwise.

### The same four roles inside every department

| Role | Owned file | Job and secondary checks |
| --- | --- | --- |
| UI / UX | `style.css` | Layout, legibility and states. Check mobile overflow, focus visibility and contrast. |
| Frontend | `app.js` | Controls, interaction and rendering. Check that user actions change the correct view. |
| Backend logic | `rules.js` | Validate, update and persist data. Check capacity, duplicate handling and reload behavior. |
| QA | `checks.js` | Write checks and report reproducible defects. Track confirmed reports, false alarms and which issues get fixed. |

The first prototype is a static browser app with a local data layer. A server or database
would be a separate task version. Everyone can inspect the current team files and public
board. Only the owner can replace a file. Every work turn includes a short visible note,
optionally addressed to a teammate. Suggestions are discretionary. In the current
controller QA can write checks and review source. Executing a team's own checks in a
sandbox remains a prerequisite for a tool-enabled pilot. QA's file never determines
the external score. Compare like roles across teams. The **team** is the outcome unit.

## One matched block

1. Pin the starter tree, brief, tools, model snapshot, generation settings, limits and
   speaker order. Make eight fresh teams for the four departments × two information
   settings. Shuffle the eight run positions within brief using a recorded seed.
   Rotate the starting speaker between briefs. Reinitialize all files and memory.
2. Deliver the assigned warm-up, then the identical brief. Allow two rounds of four
   work turns. The controller saves the initial build before disclosing any changes.
3. In **shared**, give all four requirements to every role. In **split**, deliver one
   unique requirement to each. Their union is identical. Everyone can still inspect
   the same board and team code. The assignment and grader stay outside the prompt.
4. Allow two further rounds of four turns, then seal the final build. Every department
   has 16 work turns at the same proposed 2,500-output-token limit per turn.
   Pass limits to a budget-enforcing adapter before any live run. Hold the tool set,
   context window and time limit fixed. Track actual use and delays.
5. Test both saved versions outside the team. Score blind to treatment. Report every
   slot, including failed builds. Grant no extra exchanges for low scores. An invalid
   message consumes its turn. Tag provider outages separately and retain attempt data.

### Walkthrough for the meeting

Start with a single-seat ceramics workshop. Avi books. Noor and Jules want the same
seat. At halfway, add a waitlist. The designer sees how to distinguish waiting guests.
The frontend agent knows how to list them. The data owner gets the earliest-first
promotion rule. QA gets the duplicate-name edge case. Cancel Avi's seat. Noor should
move up exactly once. Jules should remain in the queue, even after refresh.

In the lab, open **Websites**, pick Department C and choose **Split**. Share the
data owner's card, switch to QA and inspect what the board still lacks. Switch to
**Shared** to see the information control. That is a manual demonstration of
visibility. A person clicking cards does not produce observations of agent performance.

### Sample and workload

The workshop is a public development example. Exclude it from the pilot. The six
[draft briefs](website-v1.json) span two booking changes (transfers, timed holds),
two shopping changes (discount threshold, partial returns) and two board changes
(dependencies, undo archive). Before live use, write role-neutral interface contracts,
trusted solutions, test cases and deliberately faulty implementations for each.

The proposed pilot is **6 briefs × 4 departments × 2 settings = 48 fresh builds**
on one model family. This means six matched blocks across three app families.
Per brief there are 8 × 16 coding turns and 6 × 8 warm-up turns, or 176 scheduled
calls. Across the pilot that is 768 work calls and 288 preparation calls, **1,056
scheduled calls** before transport retries. The nominal output ceiling is 1,954,560
tokens. Input tokens, provider-specific charges and retry costs still require a
measured preflight. No spending is authorized by this estimate.

## Measurement and inference

- **Primary score** for one final app = 100 × new user workflows passed / new workflows
  specified. Give workflows equal weight within brief. Count a broken, non-launching app
  caused by generated code as zero. Keep infra failures missing with reasons, show
  their frequency by condition and report best/worst bounds. Never silently discard them.
- **Main comparison** per brief = (C split − D split) − (C shared − D shared), measured
  in percentage points. Report all four cell scores and both simpler differences to
  distinguish improvement in split from deterioration in shared. Estimate the mean of
  the paired differences across independent briefs. Pair repeated runs within brief
  and account for shared templates. Individual tests, chat messages and role turns
  are not separate replications.
- **Secondary outcomes** are baseline pass rate, existing workflows passing at first
  build then failing at the end, final legacy pass rate, accessibility and mobile
  checks, invalid outputs, elapsed time, tokens and cost. Show regressions as counts
  over previously passing tests. Report an empty denominator as unavailable. Report B–A and C–A as
  secondary policy comparisons, including the extra calls. C–B is exploratory
  because both choice and topic differ. Do not call it a pure topic effect. Do not condition the primary analysis
  on initial success, conversation quality or token consumption.
- **Process audit** for each of four assigned facts records the first accurate public
  mention, first acknowledgement by another role, relevant edit and linked test
  outcome. Track whether an issue is fixed after a suggestion. An edit after a message
  is temporal evidence only. Independently code a masked sample against a fixed rubric
  for topic, tone, contradictions and correct transmission. Report agreement, missing
  labels and deviations. For B record passes, valid utterances, unsolicited work discussion,
  topic changes and responses to another speaker. Audit differences in C and D
  with masked coders. Keep assignment fixed even when tone instructions fail.
  Actual counts need a validated coding scheme.
- **Feasibility, then confirmation.** Look for ambiguity, ceiling/floor effects,
  invalid responses, tone separation and run costs. Six blocks cannot settle the effect.
  Estimate dispersion without selecting the most favorable contrast. Elicit a minimum
  meaningful effect before confirmatory data, simulate power with clustering by brief
  and family, and freeze sample, prompts, settings, retries, failures, multiplicity and
  uncertainty procedure. Use fresh held-out briefs and independent seeds. Report paired
  estimates with 95% intervals across independent blocks and a separate second-model
  replication. Publish negative and inconclusive results. Stop for broken measurement
  or budget exhaustion, never for the observed direction.

## Repository and preview design

The research repository owns the controller, development fixtures and protocol.
Only the starter goes into a team repository. One repo per team **per run** avoids
old commits revealing earlier solutions. For one condition there are four independent
histories. Running both conditions requires eight. Use opaque run slots, with the
assignment map kept by the controller. The current CLI creates local independent
Git object stores with no remotes. Only the bounded JSON view goes to the responder.
These folders share a machine and are not OS sandboxes.

Before generated-code execution, isolate each job in a disposable environment with
one mounted copy, no research checkout, no credentials, no outbound network or shared
browser state, and fixed time and resource limits. Run hidden tests from a separate
trusted evaluator against the sealed build. The current same-origin browser
harness is strictly for authored software. All public example prompts and tests are
development material. Keep confirmatory tasks, test inputs and assignments private.

Use Vercel only after scoring for reviewed, sanitized static snapshots. Save the
source commit, artifact digest and preview receipt per team. If remote collaboration
is needed, use four private, access-separated mirrors or fresh private projects.
Never place an earlier solution, another department's branch, secrets or the grader
in the view available to a team. Keep deployment latency and uptime out of grading.
No remote team repositories or previews are provisioned by this version.

## Publication path

The [opportunity tracker](../opportunities.md) gives dated calls. For CHI, show a
supervisor stepping through which requirement was available, which was passed on,
and which was tested. Ask which information a supervisor needs to intervene.
Avoid a claim that the interface helps people without an appropriate human study.
Obtain any required ethics determination before collecting participant data.
For a full paper, reserve new evidence about the paired coordination effect across
tasks and models. Keep the poster and subsequent paper contributions distinct and
check prior-publication, anonymity and disclosure rules.

| Internal target | Deliverable and decision |
| --- | --- |
| 15–20 Dec 2026 | Review conditions, coding contract, comparison and supervisory question with Dr. Gao. |
| 21–28 Dec | Finish six graders, clean and faulty reference apps, isolation, ledger and cost preflight. |
| 29 Dec–7 Jan 2027 | If controls, approvals, credentials and budget are ready, run the feasibility pilot. Otherwise keep the poster focused on the prototype. |
| 8–12 Jan | Audit handoffs, failures and uncertainty. Create figures from verified records only. |
| 13–19 Jan | Draft the anonymous extended abstract, A0 poster and discussion points. Check authors, reviews, ethics and accessibility. |
| 21 Jan | CHI Posters deadline. Authors decide whether to submit. |
| Feb–May | Make revisions, power and preregister the main study, collect fresh data and replicate if funded. |
| 23 and 30 Jun | ICSE 2028 abstract and paper deadlines in 2027. Submit only when ready. |
