# Beyond Task Talk: Can a conversation before coding change which requirements reach a working website?

*Working manuscript · 21 December 2026 · Proposed experiment · No model outcomes*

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

## 1. Why study this?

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

[ChatDev](https://aclanthology.org/2024.acl-long.810/) studies role-based software
development through conversation. [CooperBench](https://arxiv.org/abs/2601.13295)
tests coding agents whose changes can conflict. In its communication ablation,
agents could reduce merge conflicts without a detectable increase in joint task
success. We therefore score the running product independently of the message log. [HiddenBench](https://arxiv.org/abs/2505.11556)
shows that distributed evidence can go unused in a group's decisions.
[WebGen-Bench](https://proceedings.nips.cc/paper_files/paper/2025/hash/6841eed8bb6a2ec49e49235c8115efee-Abstract-Datasets_and_Benchmarks_Track.html)
evaluates functional websites through interactions. Our proposed contribution is
a comparison of conversational style under two information distributions with
an observed path from a private fact to an executable user outcome. Establishing
priority requires a wider review. In particular, [EvoWeb](https://arxiv.org/pdf/2610.16402v1)
evaluates evolving requests and [SWE-Team-Bench](https://arxiv.org/html/2611.38759v1)
already splits evidence and authority among coding agents. Our narrower question
is whether the effect of a pre-brief style instruction depends on who can see
each part of a later change.

## 2. Method

Each team consists of a designer, frontend developer, data-logic developer and
QA engineer using the same DeepSeek model. The designer owns CSS. Frontend owns
the interface and event handlers. Data logic owns validation, state transitions
and persistence in the browser. QA owns test code and can send reproducible
reports. Agents may inspect their team's code and leave public suggestions for
each other. Only a file's owner can edit it. The external evaluator awards scores.
No experimental score is fed back to the team.

Before seeing the brief, A begins immediately, B may exchange casual remarks about
a subject of its choosing outside work, C chats informally about receiving feedback
and D discusses exactly the same question formally. The latter three have eight
opportunities in the same order, two per role, with 120 output tokens per opportunity.
B can pass. The controller retains the distinction between a deliberate pass,
an invalid message and a provider interruption. A pass adds no text to anyone's
conversation. A team that never speaks stays in B.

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

The public development case is a one-seat workshop with a waitlist added at the
midpoint. The pilot uses six separate briefs in booking, shopping and task management.
The full study will require held-out tasks. In these, some client policies should
have multiple defensible values. For example, one venue might hold a seat for
three minutes and another for five. Give the duration to someone other than the
data owner, vary it across briefs and use the same value for all eight builds of
a brief. Test behavior immediately before and at expiry. This reduces the chance
that an agent passes by assuming an industry convention. Logged code changes
can carry information even when no message mentions a policy.

## 3. Analysis plan

The primary outcome is the percentage of new user workflows passed on the final
build. All workflows within a brief have equal weight. A launch failure attributable
to the app scores zero. A provider outage or broken grader produces a missing
value with a reason. We will report attempted and completed slots by condition
and show how missing values affect the conclusions under best and worst cases.
An invalid model action consumes its opportunity. Poor solutions receive no
extra attempts.

For each brief, calculate the difference between C and D in the split setting
and subtract the same difference in the shared setting. Report both differences,
all four cell scores and the mean paired contrast across briefs, in percentage
points. An apparent advantage under split instructions could also arise if C
deteriorates when information is shared. We will inspect both patterns. B versus A
estimates the total effect of **offering** an optional conversation, including
additional calls. C versus A evaluates the guided feedback conversation.
C versus B changes both topic choice and participation rules and is exploratory.

For each assigned fact, record the first accurate mention, another role's
acknowledgement, an applicable edit and the independent workflow outcome.
Retain missing links and contradictions. A message followed by an edit is evidence
of sequence, with no guarantee of causation. Separately report regressions among
previously passing workflows, final original-function pass rates, mobile layout,
keyboard accessibility, confirmed QA reports, false alarms, latency and token use.
When no original workflow passed, report the regression fraction as undefined.

A masked audit will check whether the style instructions produced discernible
differences, which subjects B chose, the frequency of passing and the frequency
of work-related drift. Use independent coding, report agreement and retain all
assigned teams. We cannot infer that speech caused better work by comparing
talkative teams to silent teams within B. The decision to speak is self-selected.

The pilot contains **six matched briefs** clustered in three families. Individual
messages, tests and repeated model samples do not constitute independent tasks.
Before the main study, specify a smallest meaningful difference, simulate power
across plausible variances and shared templates, then register the sample size,
missing-data policy, correction for secondary tests, stopping rules and interval
method. Use fresh briefs, report 95% intervals and seek a separate model replication.
Retain null, negative and inconclusive findings.

## 4. What the engineering checks establish

The [saved development record](../validation/workshop-history.json) contains eight
scripted builds. The controller recorded 48 preparation slots and 128 work turns
with no provider calls. The [reference browser check](https://github.com/UnknownGod2011/agent-social-lab/actions/runs/49584308360/job/152683942038)
on 15 December passed three original and eight final checks and caught four
deliberate faults. On 21 December, an [expanded check](https://github.com/UnknownGod2011/agent-social-lab/actions/runs/50722849184/job/156518952036)
also caught a fifth fault, a missing empty-list state after the last promotion.
These are tests of the software harness. The development fixture
has access to authored solutions. It provides no comparison of agent performance.

**Model outcomes remain unmeasured.** Before inserting results, link every number
to a run manifest, frozen grader, analysis revision and reproduction command.
Report failed or unscored attempts alongside successes.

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

## 5. Limitations and review

This is a short, scheduled exchange among prompted agents. Topic freedom does
not make B a naturalistic observation of an office. C and D vary the style
instruction and the generated exchange together. The design cannot distinguish
every effect of sentiment, phrasing, verbosity or extra computation. Text-only
roles and a small static site constrain generalization. A separate human study
would be needed to claim that supervisors benefit from the interface. Obtain the
appropriate institutional determination before collecting participant data.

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
