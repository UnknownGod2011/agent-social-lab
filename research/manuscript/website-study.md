# Beyond Task Talk: Can a conversation before coding change which requirements reach a working website?

*Working methods manuscript · 21 December 2026 · Public development checks only*

## Abstract

A developer can acknowledge a new requirement yet ship a product that violates it.
This study asks whether the conversation a team has before seeing a brief changes
how it handles a late request. Four language-model agents share code and a workboard.
We vary the conversation before work and whether every agent receives the full
change or just one part. Our primary comparison holds the feedback question fixed
and varies conversational style. Two additional conditions measure the practical
value of allowing everyday conversation. We propose to link public exchanges to
file changes and independent browser tests. We have verified the recording and
replay pipeline on authored examples. The behavioral question remains open.

## 1. Introduction

### Motivation

When a supervisor sees a busy group chat, how can they tell whether a critical
detail reached the right developer? A booking application offers a precise case.
One role knows that a customer in the queue must be identified without regard to
capitalization. A second role owns validation. A third role controls what the user
sees. The website can look complete and still admit the same person twice.

Human workplace studies motivate competing predictions. [Methot et al. (2021)](https://doi.org/10.5465/amj.2018.1474)
report both positive social experiences and interruptions to work engagement.
The corresponding human states are not observed in a language model. Our study
measures behavior. A casual exchange might lead to more requests for clarification.
Formal wording might instead make the team state constraints more precisely.
Either could carry over into the team's code, or the coding task might dominate
both instructions.

### Related work

In [Bose and Sgroi's human experiment](https://warwick.ac.uk/fac/soc/economics/staff/dsgroi/draft_new_v5.pdf),
participants could talk before they knew which strategic decisions they would
face. We adapt this timing to remove opportunities to plan the task in advance.
[Lorè et al.](https://arxiv.org/html/2609.16270v1) study LLM communication
before decisions in known games. A team discussing a known problem could
benefit simply by exchanging a solution. Here we ask whether language from an
earlier, unrelated exchange carries over to subsequent work.
[Buyl et al.](https://arxiv.org/html/2508.15858v1) already compare generated
social dialogue with other forms of context before measuring persuasion and
investment decisions. Our proposed endpoint is executable software.

[ChatDev](https://aclanthology.org/2024.acl-long.810/) studies role-based software
development through conversation. [CooperBench](https://arxiv.org/abs/2601.13295)
tests coding agents whose changes can conflict. In its communication ablation,
agents could reduce merge conflicts without a detectable increase in joint task
success. We therefore score the running product independently of the message log.
[Stasser and Titus](https://www.uni-muenster.de/imperia/md/content/psyifp/aeechterhoff/vorlesungkommunikation/stasser_titus_unsharedinfogroupdisc_jpsp1985.pdf)
show how human groups can miss privately held evidence. [HiddenBench](https://arxiv.org/abs/2505.11556)
studies this problem in LLMs. A distributed build can succeed with partial
knowledge if each fact already reaches someone able to act on it.
[WebGen-Bench](https://proceedings.nips.cc/paper_files/paper/2025/hash/6841eed8bb6a2ec49e49235c8115efee-Abstract-Datasets_and_Benchmarks_Track.html)
evaluates functional websites through interactions. [EvoWeb](https://arxiv.org/pdf/2610.16402v1)
evaluates evolving requests and [SWE-Team-Bench](https://arxiv.org/html/2611.38759v1)
already splits evidence and authority among coding agents.

### Research gap

Two close preprints challenge a broad claim about conversational style.
[Keluskar et al.](https://arxiv.org/html/2606.27443v2) report different
interaction patterns with little change in milestone completion under different
personality profiles. [Ding et al.](https://arxiv.org/html/2607.05659v1) vary
personas during programming and review. We propose a shorter intervention that
ends before the brief, with the exchange retained in memory. The question is
whether its effect depends on **who can see each part of a later change**.
We can trace individual constraints through messages, code and executable user
outcomes, including paths with no visible handoff.

### Research questions, hypotheses and competing explanations

1. **Does pre-coding style change the effect of splitting requirements?**
   The primary hypothesis is a nonzero interaction in either direction.
   Casual feedback talk could encourage clarification or premature assent.
   Formal talk could increase precision or discourage challenges. An equal
   style difference under both settings would give a zero interaction.
2. **What is the value and cost of offering everyday conversation?** Teams
   may speak or stay silent. Additional context can help, distract or simply
   increase cost. Compare all teams as assigned.
3. **Where can a requirement be lost?** Examine whether a fact was visible,
   discussed, acted on and verified. A post can go unanswered while a test
   or code change communicates the same requirement. These are descriptive
   observations.

## 2. Method

### Agent architecture

In the proposed pilot, each team has a designer, frontend developer, data-logic
developer and QA engineer using the same DeepSeek model. The designer owns CSS. Frontend owns
the interface and event handlers. Data logic owns validation, state transitions
and persistence in the browser. QA owns test code and can send reproducible
reports. Agents may inspect their team's code and leave public suggestions for
each other. Only a file's owner can edit it. The external evaluator awards scores.
No experimental score is fed back to the team.

The [controller](../../engine/webstudy.py) supplies the role, latest files,
prior public conversation and cumulative workboard on each development turn.
A valid work response contains a short board note, a role ID or null and a
complete replacement source or null. An addressee marks a public direction,
without a private channel or explicit reply ID. A rejected submission updates
neither the board nor the files. Retain it in the restricted audit log and
distinguish format, content limits, truncation and infrastructure failures.

### Communication conditions

Before seeing the brief, A begins immediately, B may exchange casual remarks about
a subject of its choosing outside work, C chats informally about receiving feedback
and D discusses exactly the same question formally. The latter three have eight
opportunities in the same order, two per role, with 120 output tokens per opportunity.
B can pass. The controller retains the distinction between a deliberate pass,
an invalid message and a provider interruption. A pass adds no text to anyone's
conversation. A team that never speaks stays in B.

The [exact C and D question](../protocol/website-v1.json) is “What is it
like to receive feedback on something you have made?” The style instruction
changes between arms. The work instructions stay fixed for the same role
and information setting.

### Website assignment

Teams start from matching repositories and receive eight coding turns. The
controller saves the first version, reveals the change and allows eight further
turns. The proposed limit is 2,500 output tokens per work turn. Every developer
sees the entire change in the shared setting. In the split setting, each role sees
one of four cards. Their union is identical. Each brief therefore has eight
independently initialized builds. We shuffle run positions within a brief, rotate
the first speaker across briefs and record the order. Scheduling seeds do not
guarantee deterministic model output.

The change arrives halfway through the allocated turns. Teams can have different
amounts of working software at that point. [DynaRev, §§3.2 and 7.3](https://arxiv.org/html/2610.40133v1)
illustrates why action count and task progress can diverge in web navigation.
Waiting for a working first build would give struggling teams additional turns
or exclude them. Instead, report the initial workflow scores for every cell
alongside final scores. Preparation precedes those scores, so conditioning the
primary contrast on first-build success could distort it.

The [public development case](../protocol/website-v1.json) starts with booking
one seat by name, cancellation, remaining capacity, overbooking prevention and
state restoration on refresh. The waitlist is revealed at the midpoint.
The pilot uses six separate briefs in booking, shopping and task management.
The full study will require held-out tasks. In these, some client policies should
have multiple defensible values. For example, one venue might hold a seat for
three minutes and another for five. Give the duration to someone other than the
data owner, vary it across briefs and use the same value for all eight builds of
a brief. Test behavior immediately before and at expiry. This reduces the chance
that an agent passes by assuming an industry convention. Logged code changes
can carry information even when no message mentions a policy.

### Separate exploratory workshop for the research meeting

The [meeting adapter](../../engine/meeting.py) specifies four fresh teams,
one per A–D condition. They receive a fixed HTML shell, empty implementation
files, the one-seat booking brief and **split instructions only** for the
change. The [runner](../../scripts/meeting_run.py) specifies `deepseek-flash`.
Preparation precedes a common 120-minute maximum coding window. Two work
rounds fall before minute 60 and two after it, with one turn per role per
round. At minute 60 all teams become eligible for the change regardless of
readiness. Each agent first receives its card on its own next turn. The
schedule allows up to 64 work calls and 24 preparation calls, 88 in total.
These are limits. Retain snapshots, invalid turns, missed opportunities and
interruptions. Actual activity can occupy a fraction of the window.

The [request builder](../../providers/workshop.py) sends a fresh JSON request
at temperature zero with thinking disabled. Conversation enters development
through the messages included in the role's input. If everyone in B passes,
the first work input can be identical to A's despite the extra calls. An
identical replay cannot distinguish which team generated the text. This
limits the mechanism we can test to the consequences of retained context.

This demonstration changes the division of labor. The UI engineer can now
implement the ordered list and empty state directly. The application engineer
handles storage separately from the booking rules.

| Role | Owned source | Responsibility |
| --- | --- | --- |
| UI engineer | `view.js`, `style.css` | Render the page, including keyboard focus and visible queue states. |
| Application engineer | `app.js` | Connect controls to the rules and display. Save and restore state in the browser. |
| Booking engineer | `rules.js` | Define pure booking, cancellation and validation functions. |
| QA and integration engineer | `checks.js` | Write checks, review source and post reproduction steps and suggested fixes on the public team board. |

Each role receives one change card and can read the shared code and board.
The controller restricts file edits by owner. Scripts in the resulting page
can still affect one another. The adapter combines the view and application
scripts for evaluation. Internal QA can inspect source and propose tests.
The controller does not run those tests. Only independent browser checks
establish a workflow pass.

The booking engineer receives the first-in, first-out rule directly. Another
developer might also guess it. A passing promotion test therefore tells us
little about communication. For a more informative trace, check whether QA's
case-insensitive duplicate rule appeared in a note or test **before** another
role implemented it. Record which owner still had a turn to respond. Timing
alone cannot establish influence.

These four cases will be described separately and excluded from pilot and
confirmatory analyses. One team per condition on one public task cannot
establish a style effect. Without a shared-information comparison we cannot
estimate the interaction below.

### Proposed richer task for a separate version

Clayhouse would add a professional ceramics-studio landing page, workshop
discovery and details, location, materials, pricing and FAQs. Teams would
choose their own brand, layout and palette. The Saturday beginner class
would run from 10 am to noon with one remaining seat at ₹1,500 including
materials. Require accessible responsive navigation, validation, useful errors,
booking, cancellation, capacity and refresh persistence. Pilot grader coverage
and achievable coding budgets before assigning it. The meeting brief contains
none of this studio-specific information. Exclude those expectations from
its grade.

## 3. Analysis plan

### Independent evaluation

The primary outcome is the percentage of new user workflows passed on the final
build. All workflows within a brief have equal weight. A launch failure attributable
to the app scores zero. A provider outage or broken grader produces a missing
value with a reason. We will report attempted and completed slots by condition
and show how missing values affect the conclusions under best and worst cases.
An invalid model action consumes its opportunity. Poor solutions receive no
extra attempts.

Seal both versions before examining the communication record. Assign opaque
IDs, withhold treatment labels and transcripts, and let the product reviewer
see only the brief, integrated files, isolated browser output and captures.
Record accidental unmasking, untestable items and infrastructure failures.
Lock judgments with file hashes and test evidence before joining the messages.
The unit of assignment is a team build. No composite winner is defined.

| Dimension | Evidence to keep for every build |
| --- | --- |
| Original features | Repeat the same reservation, cancellation and capacity workflows at both checkpoints. Include reload where specified. Show each verdict, the failed step and the change in verdict. |
| Workshop change | The [browser grader](../../web/scripts/grader/workshop.mjs) checks ordered entry and input reset, promotion, queue persistence, duplicate prevention and blank names. Count each sequence once. Several depend on a working reservation. |
| Integration probes | Separate follow-up checks for cancelling promoted users, rebooking after draining the queue and carrying a saved booking from the first version into the second. Report a blocked prerequisite explicitly. |
| Interface and engineering | Attach viewport, capture and keyboard steps to observations about hierarchy, consistency, responsive layout, navigation, focus and error feedback. Cite files and lines for maintainability, coupling and defects. Preserve independent ratings and disagreements. |
| Productivity | Count attempted calls, valid responses, accepted edits with a real diff, rejected actions and passes separately. Keep token counts and priced usage distinct from budget reservations. Report request latency by phase, elapsed time, waiting and interruptions. Parallel request times can overlap. |

For each brief, calculate the difference between C and D in the split setting
and subtract the same difference in the shared setting. Report both differences,
all four cell scores and the mean paired contrast across briefs, in percentage
points. An apparent advantage under split instructions could also arise if C
deteriorates when information is shared. We will inspect both patterns. B versus A
estimates the total effect of **offering** an optional conversation, including
additional calls. C versus A evaluates the guided feedback conversation.
C versus B changes both topic choice and participation rules and is exploratory.

For missing scores, bound the interaction by assigning 0 to missing C-split
and D-shared cells and 100 to missing D-split and C-shared cells for the
lower bound. Reverse the assignments for the upper bound. Preserve the
known component scores for partially measured teams. Report bounds alongside
available estimates. A wide range limits what the comparison can establish.

### Communication analysis

For each assigned fact, record the first accurate mention, another role's
acknowledgement, an applicable edit and the independent workflow outcome.
Retain missing links and contradictions. A message followed by an edit is evidence
of sequence, with no guarantee of causation. Separately report regressions among
previously passing workflows, final original-function pass rates, mobile layout,
keyboard accessibility, confirmed QA reports, false alarms, latency and token use.
When no original workflow passed, report the regression fraction as undefined.

Following [Clark and Brennan](https://web.stanford.edu/~clark/1990s/Clark%2C%20H.H.%20_%20Brennan%2C%20S.E.%20_Grounding%20in%20communication_%201991.pdf),
separate signs of acknowledgement from subsequent relevant action. Use a
private evidence table with a row per fact, initial recipient, eligible
implementer, time-ordered notes and source diffs, remaining opportunities,
counterevidence and independent verdict. Label directly assigned, previously
implemented, text-visible, code-visible, both and unresolved paths. Link a
specific reply only when its content supports the link. Preserve alternative
readings. A shared codebase makes silent adoption possible.

| Proposed measure | Numerator and denominator within a team and phase |
| --- | --- |
| Participation and repetition | Each role's public messages over all published messages. Count later exact repeats over all messages. Review near matches, repeated phrasing, generic acknowledgements and apparent contradictions separately against the original wording. |
| Relevant response | Distinct questions or actionable requests receiving an answer, challenge or relevant clarification over all such items. Also report how many lacked a subsequent recipient turn and the rate among those with an opportunity. |
| Suggestion uptake | Distinct actionable suggestions followed by a consistent owner edit over all such suggestions. Explicit agreement, rejection and unresolved status are separate codes. A coincident edit alone gives no attribution. |
| QA resolution | Independently confirmed defects subsequently verified as fixed over confirmed defects. List unverified reports, false alarms and remaining confirmed defects. Give report-to-verification times or an interval if only checkpoints exist. |
| Requirement disclosure and delivery | Facts stated accurately on the board over assigned facts. Separately show verified facts over independently testable facts, with untested facts listed. Several facts may map to one workflow. |
| Communication resources | Tabulate tokens, charges and elapsed request time for preparation separately. Mixed work turns contain source and text. Without segment accounting, report joint work cost and visible note length only. |

A denominator of zero is unavailable. Check repeated request identifiers and
replayed records before labeling model repetition. Preserve genuine repeated
language. Evaluate claimed progress against contemporaneous diffs and record
later evidence before classifying silence, contradictions or apparent context
loss. None of these codes directly measures a mental state.

A masked audit will check whether the style instructions produced discernible
differences, which subjects B chose, the frequency of passing and the frequency
of work-related drift. Use independent coding, report agreement and retain all
assigned teams. We cannot infer that speech caused better work by comparing
talkative teams to silent teams within B. The decision to speak is self-selected.

### Future experiments and power

The pilot contains **six matched briefs** clustered in three families. Individual
messages, tests and repeated model samples do not constitute independent tasks.
Before the main study, specify a smallest meaningful difference, simulate power
across plausible variances and shared templates, then register the sample size,
missing-data policy, correction for secondary tests, stopping rules and interval
method. Use fresh briefs, report 95% intervals and seek a separate model replication.
Retain null, negative and inconclusive findings.

The pilot's 48 builds and 1,056 scheduled calls are for feasibility. The
following sensitivity calculation illustrates the scale of a separate study.
Suppose independent template families each contribute two held-out briefs,
with two fresh replications of all eight cells per brief. Average the paired
interaction across replications, then briefs, then families with equal
weights. Use the family means as independent units for a two-sided 5% test
and 95% t interval. At a hypothetical 10 percentage point target difference,
the normal approximation for 80% power is
`ceil(((1.96 + 0.842) × SD / 10)²)`. SD is the standard deviation of family
means in percentage points. The numbers below are assumptions for planning.

| Assumed SD | Approximate independent families | Builds at 32 per family |
| ---: | ---: | ---: |
| 15 | 18 | 576 |
| 20 | 32 | 1,024 |
| 30 | 71 | 2,272 |

Before registration, justify the target difference in terms of user-visible
failures. Follow [Morris, White and Crowther](https://arxiv.org/abs/1712.03198)
to simulate 10,000 datasets per candidate design at zero and both signs of
the target. Generate bounded workflow outcomes with correlated difficulty,
family-specific style interactions, shared prerequisites, variation between
model draws and both balanced and arm-specific outages. Calibrate to the
marginal interaction. Report false-positive rates, coverage, power and Monte
Carlo uncertainty. Choose a fixed affordable design with adequate error
control and at least 80% power across defensible scenarios or retain a
feasibility claim. Hold the primary comparison fixed and apply Holm correction
to the two secondary policy tests. No follow-up calls are approved here.

## 4. Results

### What the engineering checks establish

The [saved development record](../validation/workshop-history.json) contains eight
scripted builds. The controller recorded 48 preparation slots and 128 work turns
with no provider calls. The [reference browser check](https://github.com/UnknownGod2011/agent-social-lab/actions/runs/49584308360/job/152683942038)
on 15 December passed three original and eight final checks and caught four
deliberate faults. On 21 December, an [expanded check](https://github.com/UnknownGod2011/agent-social-lab/actions/runs/50722849184/job/156518952036)
also caught a fifth fault, a missing empty-list state after the last promotion.
These are tests of the software harness. The development fixture
has access to authored solutions. It provides no comparison of agent performance.

**No model outcomes are disclosed in this draft.** Before inserting results,
require independent audit, author review and release approval. Link each value
to a manifest, frozen grader, analysis revision and reproduction command.
Report failed or unscored attempts alongside successes. Keep the split-only
meeting cases separate from the planned eight-cell comparisons.

## 5. Discussion

### Interpreting a failed handoff

Consider a transfer between two classes. QA alone receives a rule protecting
two reservations under the same name. Suppose the final app fails the
duplicate-destination workflow. The first possibility is that the attempted
move deleted the original booking. A second possibility is that the scheduler
prevented the customer from booking both sessions in the first place. Both
fail the user journey. Only the first gives evidence about what the move did.
We therefore record the failed step alongside the binary verdict. A researcher
must trace the requirement through the board and code before interpreting a
failure as a missed handoff. Even a passing app could have guessed the rule.

The [transfer controls](../validation/transfer-2026-12-21.md) also include an
app that satisfies all four new workflows but breaks cancellation after a
move. We report seat reuse as a separate integration check. A regression
requires a previously passing original workflow to fail when repeated.
This distinction follows [EvoWeb, Appendix D.1](https://arxiv.org/pdf/2610.16402v1).

### What a correct deadline tells us

Our [timed booking check](../validation/holds-2026-12-21.md) starts two holds
one minute apart. At minute three, only the first should expire. By minute four
both seats should be available. A shared timer can return the right final count
while depriving the second guest of a minute. We inspect the named guests and
the free-seat count at each step, counting the entire sequence as one workflow.
Resource occupancy over simulated time also appears in
[TimeArena, §3.2](https://aclanthology.org/2024.acl-long.215.pdf).

In the split version, the data developer knows the duration directly. A correct
deadline can therefore arise without a handoff. QA receives the requirement
to reject late confirmation, but a developer might infer that rule from expiry.
For each rule the proposed audit distinguishes direct access, observed transfer
through messages or code, and success without a visible transfer. The last
category leaves the mechanism unresolved.

## 6. Threats to validity and limitations

An interaction could reflect prompt length, format compliance or earlier
access to a required interface. [Structured output studies](https://aclanthology.org/2026.aacl-long.209/)
motivate checking the transport from response to board. Tabulate opportunities,
observed replies, rejected formats, accepted edits and visible messages by
role and assigned arm. Excluding teams with invalid responses would select
on post-assignment behavior. For a future version, qualify a common schema
with neutral examples before freezing all prompts. A separate experiment
could randomize matched-length versions of the same prior transcript,
independently checked for equivalent content, to isolate register more closely.

This is a short, scheduled exchange among prompted agents. Topic freedom does
not make B a naturalistic observation of an office. C and D vary the style
instruction and the generated exchange together. The design cannot distinguish
every effect of sentiment, phrasing, verbosity or extra computation. Text-only
roles and a small static site constrain generalization. A separate human study
would be needed to claim that supervisors benefit from the interface. Obtain the
appropriate institutional determination before collecting participant data.

## 7. Conclusion

The authored controls demonstrate why recording just a final seat count
or a busy board can miss a failed user journey. The proposed test pairs
evidence of communication with a separate decision about working software.
Whether preparation helps teams move private requirements into functioning
code remains open.

## Verified references and disclosure

The [annotated source register](../literature/closest-work.md) links the
primary papers, sections checked and limits of each comparison. The
[publication roadmap](../opportunities.md) lists review and ethics checks.

Primary sources above were checked on 21 December 2026. This draft received
AI assistance with literature synthesis, protocol design, code and writing.
Authors must verify the sources, analysis and venue disclosure requirements
before submission. The [versioned protocol](../protocol/website-v1.md) records the
amendment to B. The earlier supplier manuscript is a separate investigation.

### Claim and assistance record

| Claim | Evidence and scope |
| --- | --- |
| The scripted workshop replays reproducibly | [Seed 1512 archive and audit](../validation/website-2026-12-21.md). The archive contains no provider responses. |
| Specific implementation mistakes are observable | [Paired browser controls and commands](../validation/transfer-2026-12-21.md). The examples are public development fixtures. |
| Matching the final seat count can hide premature release | [Staggered hold and single-timer control](../validation/holds-2026-12-21.md). This demonstrates a grading failure mode in authored software. |
| A style effect, an office-chat benefit or improved human supervision | Open questions. None has a measured estimate here. |

On 21 December, Codex helped author the transfer fixtures, evaluator, adversarial
test cases, literature comparison and this methods text. An additional coding
agent checked the implementation. The authors still need to review the claims,
disclosures, proposed scoring boundaries and study design.

On 21 December, Codex also helped build and review the timed-hold controls,
check the temporal-task literature and draft the timing limitations above.
It helped document the exploratory workshop and
[review evidence on role assignments](../literature/closest-work.md).
