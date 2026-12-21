# Closest work and controls: bounded first pass

## Website task • 21 December 2026

The new [study plan](../protocol/website-v1.md) asks about an interaction between
pre-task conversational style and access to a later change request. This is a
candidate contribution. The following primary records and abstracts were checked
on 15 December and revisited on 21 December. No benchmark assets were copied or adapted.

| Related work | Prior contribution | Boundary for this project |
| --- | --- | --- |
| [ChatDev, ACL 2024, §4.2, Table 4](https://aclanthology.org/2024.acl-long.810.pdf#page=7) | The reported executability score fell from 0.88 to 0.58 when role instructions were removed. Those instructions included specific design and review priorities. | Keep duties explicit and matched across teams. The ablation cannot isolate the value of a job title or identify the best division of work. |
| [TeamBench, preprint v1, §§2.1, 3.3 and 3.7](https://arxiv.org/html/2605.07073v1) | Separate containers restrict access to requirements, editing and certification. Verifiers sometimes approve work rejected by the deterministic grader. The estimated error rate depends on how missing verdicts are counted. | Our controller limits file replacement while all teammates can read the shared source. Distinguish QA advice from an independent browser verdict. Report missing checks separately. |
| [CooperBench, arXiv:2601.13295](https://arxiv.org/abs/2601.13295) | Studies coordination failures on collaborative coding tasks, including inaccurate communication and unmet commitments. | Measure both disclosure of a constraint and the subsequent behavior of the running software. |
| [WebGen-Bench, NeurIPS 2025](https://proceedings.nips.cc/paper_files/paper/2025/hash/6841eed8bb6a2ec49e49235c8115efee-Abstract-Datasets_and_Benchmarks_Track.html) | Evaluates functional website generation with curated feature tests. | The website itself and functional grading are existing ideas. Vary information distribution and pre-task exchange while holding functionality fixed. |
| [HiddenBench, Li et al., §3 and Table 3](https://arxiv.org/html/2505.11556) | The task requires pooling information to identify the best option. Prompting agents to disclose their information improves accuracy while leaving failures. | A familiar waitlist policy may be guessed or supplied directly to its implementer. Mark those possibilities before interpreting a correct workflow as a handoff. |
| [Methot et al., AMJ 2021](https://doi.org/10.5465/amj.2018.1474) | The abstract reports positive social and distracting effects of workplace small talk in people. | Treat both directions as plausible. Do not infer agent emotions from message frequency. |

**Methods check, 21 December.** [ChatDev §3.1](https://aclanthology.org/2024.acl-long.810.pdf)
organizes development as sequential conversations. We give every team the same
work phases. [CooperBench Fig. 4](https://arxiv.org/html/2601.13295v2) distinguishes
the effect of communication on merge conflicts from its effect on task success.
We hold file ownership fixed and score the resulting behavior. A reduction in
confusion or a longer conversation cannot substitute for passing workflows.
WebGen-Bench was checked at the abstract level. These sources do not establish
that optional office conversation will transfer to development. That is an
empirical question. The B change means C versus B now varies participation
rules as well as topic. Restrict the primary style test to C versus D.

**Workshop design decision.** In the [exploratory meeting plan](../manuscript/website-study.md#separate-exploratory-workshop-for-the-research-meeting),
the UI engineer controls both markup and styling. This removes the need to ask
another role to create the ordered list. Splitting storage into a dedicated role
instead would leave most interface work with one developer. A server would
change both the task and the grader. Equal turns do not equalize role difficulty.
Keep ownership constant across the four teams and exclude these examples from
the pilot. As the DynaRev timing comparison below suggests, report readiness
at the fixed release time even if an initial build is incomplete.

A positive effect is unnecessary for the study to be informative. Concretely
compare which details appeared in messages versus in code alone. Test outcomes
can contradict board impressions in either direction.

### Conversation before coding · checked 21 December 2026

This targeted search covered small talk before task revelation, pre-play
communication, conversational style, personality, hidden information and
collaborative programming. We inspected primary texts on author sites, arXiv
and ACL Anthology. The search is selective. The arXiv links below identify
preprint versions. Repeat the search and check publication status before
submission. We have no basis for a priority claim.

| Closest design or measurement | What it rules out or suggests |
| --- | --- |
| [Bose and Sgroi, pp. 1–3](https://warwick.ac.uk/fac/soc/economics/staff/dsgroi/draft_new_v5.pdf) and [Cashman, Maciejovsky and Wernerfelt, pp. 1–4](https://web.mit.edu/bwerner/www/papers/smalltalk.pdf) | Human experiments already place conversation before participants know their subsequent decision problem. Keep the coding brief hidden during preparation. Human beliefs and cooperation rates cannot calibrate an agent effect. |
| [Stasser and Titus, JPSP 1985, p. 1467](https://www.uni-muenster.de/imperia/md/content/psyifp/aeechterhoff/vorlesungkommunikation/stasser_titus_unsharedinfogroupdisc_jpsp1985.pdf) | Human decision groups can favor initially shared information when individual profiles point toward a misleading choice. Splitting software requirements creates partial knowledge, but a role may implement its card without another member's help. Record which facts actually require another owner. |
| [Clark and Brennan, Grounding in Communication, pp. 2–4 of PDF](https://web.stanford.edu/~clark/1990s/Clark%2C%20H.H.%20_%20Brennan%2C%20S.E.%20_Grounding%20in%20communication_%201991.pdf) | Acknowledging and taking a relevant next turn give different evidence of understanding. Code visible responses and later implementation separately. An edit may also come from reading code. |
| [Buyl et al., §§3.1–4](https://arxiv.org/html/2508.15858v1) | A direct precedent for informal LLM exchanges before measurement. The authors compare generated rapport, scripted histories and system framing using questionnaire, investment and persuasion outcomes. Their initiator receives a seed instruction. Our B allows everyone to pass and the final outcome is independently executed software. |
| [Lorè, Zhu and Heydari, §3](https://arxiv.org/html/2609.16270v1) | LLM dyads exchange nonbinding messages before choosing actions in known payoff games. Our proposed intervention ends before the participants see the task. Retaining earlier messages makes ordinary context carryover a viable explanation. |
| [Keluskar, Bhattacharjee and Liu, §§3–4](https://arxiv.org/html/2606.27443v2) | This close competitor assigns personality profiles to agents including three-person coding teams. They examine suggestions, disagreement and acknowledgement, and report changes in interaction with little change in milestone completion. Conversational differences on their own would add little here. |
| [Ding, Zimmermann and Ahmed, §III](https://arxiv.org/html/2607.05659v1) | Personas including communication style already feature in planning, implementation and code review. Isolate a finite pre-brief instruction, use identical work prompts afterward and test a surprise change. |
| [Mediratta et al., ParallACT, §2](https://arxiv.org/html/2611.00314v1) and [Zhang et al., AsynCodeBench, §§3.2–3.3](https://arxiv.org/html/2609.32662v1) | Private coding requests in a common repository and dependency checks during integration both have precedents. Two snapshots only locate a fix within a broad interval. Keep the time of a proposed edit distinct from verified resolution. |
| [Ren et al., MSEval, abstract](https://arxiv.org/abs/2607.27877) | Teams already build applications from scratch under different coordination structures, with quality, latency and cost outcomes. A four-way website showcase would replicate only part of that question. |
| [Kumar et al., AACL-IJCNLP 2026, abstract](https://aclanthology.org/2026.aacl-long.209/) and [Verma, §§3.1 and 4.4](https://arxiv.org/html/2610.33949v1) | Output format and schema violations merit separate measurement. Count rejected actions by reason and role. A validator can block an otherwise useful contribution. Effects from other tasks cannot be transferred quantitatively. |

**Narrow contribution to test.** Does the contrast between two pre-brief styles
on the same question change when the same late requirements must cross role
boundaries? Compare shared with split delivery and measure unambiguous user
outcomes. Pair each fact with the receiving role, observable paths through text
and code, and an independently graded behavior. A split-only demonstration
cannot identify this interaction. The controller resends visible conversation
as context. Exact transcript replay would simply supply the same input.
A future control could randomize equally long histories with matched content
and different register, testing wording apart from changes in subject matter.
Keep it separate from the current protocol.

### Late changes and distributed work · checked 21 December 2026

These preprints narrow the contribution. No datasets, code or scores were imported.

| Primary method | Overlap and implication for the transfer task |
| --- | --- |
| [Nukrai et al., EvoWeb, Oct 2026, §§3.1–3.3 and App. D.1, Table 9](https://arxiv.org/pdf/2610.16402v1) | Evolving sites already have functional, integration and backward tests. An old feature may never have worked. Reuse identical original tests at both snapshots and distinguish a loss from a persistent failure. |
| [Meng et al., WebRISE, June 2026, §§3.2 and 4.3](https://arxiv.org/html/2606.03220v1) | Requirements can be evaluated through observable state transitions. Test both rosters and capacities, including after reload. Log failed setup separately from a failed move. |
| [Wang et al., SWE-Team-Bench, Nov 2026, §§4.1 and 5](https://arxiv.org/html/2611.38759v1) | Coding teams with private evidence and scoped authority already exist. Preserve independent product checks even when the board appears to show a complete handoff. |
| [Chen et al., Dec 2026, §§1 and 10–13](https://arxiv.org/html/2612.04274v1) | Handoff experiments vary information and prompt format. Output truncation can differ across arms even with a common cap. Log finish reasons and visible token counts by cell. Keep truncated attempts in the assigned slots. |

The [earlier review](https://github.com/UnknownGod2011/agent-social-lab/pull/8)
also flags social priming in [Buyl et al., §3.1 and Appendix C](https://arxiv.org/html/2508.15858v1)
and the limits of inferring content from timing in
[Destefanis and Aste, §4](https://arxiv.org/html/2608.16801v1).
The open question is whether *pre-brief style* changes the gap between shared
and distributed late instructions. Identical requirements across the block
do not guarantee equivalent input lengths or equal salience. In an unseen
block, pair an ordinary default with a different plausible client policy across
briefs to estimate how often the implementation could be guessed. Review
adjacent studies and licenses again before claiming novelty or reusing material.

### When a change arrives and when a hold expires · checked 21 December 2026

| Primary method | Relevance and boundary |
| --- | --- |
| [Yikai Zhang et al., TimeArena, ACL 2024, §§3.2–3.3](https://aclanthology.org/2024.acl-long.215.pdf) | Actions occupy objects until their simulated duration elapses. This is a text-based multitasking environment. For booking software, track each guest and the available seats after each tick. Two holds with different start times can expire together incorrectly even when the final count is right. Our three-minute rule comes from our own brief. |
| [Shiqi Zhang et al., DynaRev v1, 29 October 2026, §§3.2 and 7.3, Fig. 6](https://arxiv.org/html/2610.40133v1) | In web navigation a task milestone can occur at different fractions of the action sequence. A fixed turn count in our coding study equalizes the allocated work before the change while allowing different first-build readiness. Releasing the change only on a working build could select teams based on behavior already affected by preparation. |

Prior work covers both temporal constraints and changing goals. The proposed
contribution concerns conversational style and the distribution of late
instructions across code owners. A timing rule given directly to its implementer
provides little evidence about communication. Before using held-out tasks,
record who knows each policy, who can implement it and what plausible default a
solver could infer without an exchange. Neither paper establishes a style effect.

## Earlier evidence and decision tasks

**Verified:** 2026-12-08. **Task:** BTT-002, partial. **Research base:**
`93a7138f1972bcd8f3967c4bd2dc63601b577970`.

This is an evidence matrix for the proposed design, not a systematic review or a
claim of priority. Publication metadata and the specific supported observations
below were checked against publisher, author, or author-deposited sources.
Full-text coverage is stated rather than implied. Neither provider inference nor
reanalysis of external results was performed. The historical proposal remains
unchanged.

## Current assessment

**Broad novelty claims are not defensible.** Distributed-information failures,
communication protocols, information sharing versus integration, social prompting,
and collaboration benchmarks are already studied. [L1–L6, L9–L12] Small talk also
appears explicitly in prior LLM social-interaction evaluation. [L8]

The narrower **candidate contribution** is the controlled comparison of reciprocal
informal work-adjacent conversation with a formal discussion of the same vignettes,
before new private task facts arrive, under equal formal work opportunities and
objective repeated-team outcomes. That combination still needs full prompt-level
comparison against closest work and researcher review. No source in this bounded
pass establishes that the combination is unprecedented.

## Evidence matrix

| Work and verified publication status | What the inspected primary source supports | Overlap and consequence for this study |
| --- | --- | --- |
| **L1 — Li, Naito & Shirado (2026), HiddenBench.** ICML 2026; PMLR 306:69250–69268. Publisher record, arXiv v4 methods/prompts and pinned official artifact inspected; see follow-up below. | A 65-task benchmark compares distributed and complete information and tests communication interventions. | The candidate distinction remains pre-task C/E before fresh private facts, not communication improvements generally. Inspect intervention content, information exposure and resource matching before making a distinguishing claim. |
| **L2 — Toxtli & Delaflor (2026), Hidden Profile Decision Making in Multi-Agent LLM Groups.** CSCW Companion 2026, 5-page exploratory poster paper; DOI `10.1145/3785651.3831525`. Full publisher-production HTML inspected, especially §§3–5. | Three-agent hiring groups compare synchronous/asynchronous channels and shared/hidden information. The paper distinguishes surfacing facts from integrating them and discusses a post-review length-only control. | Very close conceptual and CSCW overlap. Communication volume, context available at composition, vote parsing, and checkpoint availability are confounds to address explicitly. **Do not use its headline effect sizes or p-values for our power plan without resolving the authors' deposit warnings below.** |
| **L3 — Akata et al. (2025), Playing repeated games with large language models.** *Nature Human Behaviour* 9:1380–1390; DOI `10.1038/s41562-025-02172-y`. Publisher abstract/indexed article passages inspected; full text not retrieved. | Repeated games test cooperation/coordination with other models, strategies and people. Opponent information and social chain-of-thought prompting alter behavior and can improve coordination. | A conversation about colleagues' preferences may work through partner modeling or strategic preparation. The formal and private-reflection controls matter; a gain would not isolate warmth, rapport, or an emotional state. |
| **L4 — Zhu et al. (2025), MultiAgentBench.** ACL 2025 long paper, pp. 8580–8622; DOI `10.18653/v1/2025.acl-long.421`. ACL metadata and abstract inspected. | Multiagent tasks measure completion and collaboration through milestones; the work compares communication topologies and group-discussion/cognitive-planning strategies. | Coordination and process metrics are not themselves new. Explain the value of exact objective scoring and the causal pre-task manipulation; do not claim general superiority from one synthetic procurement domain. Full methods and task licenses still need inspection before any reuse. |
| **L5 — Qian et al. (2026), CollabBench.** ICML 2026; PMLR 306:100787–100848. Publisher metadata and abstract inspected. | Cooperative-game agents are evaluated/trained with varied player profiles; the approach combines task efficiency and affective adaptation in its reward design. | Socially responsive collaboration is prior work. Our claim should concern a fixed-model protocol intervention, not training gains or simulated affect as evidence of real emotion. Do not treat their affective metric as validated for our agents. |
| **L6 — Babu et al. (2026), Consilience.** Author preprint, `arXiv:2608.20564v1`, submitted 20 August 2026. Abstract and version record inspected; peer-reviewed publication not verified. | A controller selects speakers and communication actions using uncertainty, disagreement, evidence gain, redundancy and premature consensus in hidden-profile reasoning. | Evidence routing, challenging and early-consensus measures overlap strongly. Distinguish our fixed pre-task intervention from adaptive within-task control. Do not quote the preprint's guarantee as established for our system or ignore its additional computation when comparing costs. |
| **L7 — Methot, Rosado-Solomon, Downes & Gabriel (2021), Office Chitchat as a Social Ritual.** *Academy of Management Journal* 64(5):1445–1471; DOI `10.5465/amj.2018.1474`. Publisher metadata and authors' Rutgers abstract inspected. | A three-week human experience-sampling study concerns everyday non-core-task conversation and reports both positive social-emotional associations and disruption of work engagement. | Human motivation, not evidence of the same mechanism in LLMs. Vignettes about questioning, uncertainty and collaboration preferences may be useful preparation rather than ordinary small talk. Retain the more precise intervention label and allow harmful/null effects. |
| **L8 — Liang, Zhu & Yang (2024), AntEval.** Author preprint, `arXiv:2401.06509v3`, 5 March 2024; record calls it preliminary ongoing work. Abstract and version record inspected. | Evaluates multi-character LLM social interaction, explicitly including small talk, with information-exchange and expressiveness metrics. | Prevents “first study of LLM small talk” language. Read the full task/metric specification before deciding whether it is a measurement baseline; social-interaction quality and later objective team performance are different outcomes. |
| **L9 — Zhang et al. (2026), SILO-BENCH.** ACL 2026 long paper, pp. 29379–29398; DOI `10.18653/v1/2026.acl-long.1354`. Publisher metadata and abstract inspected. | Thirty algorithmic tasks vary information-sharing complexity, protocol, agent count and model. Evaluation separates exact success, token consumption and communication density; the authors report that active communication does not ensure effective distributed reasoning. | Distributed-information coordination and these resource/process metrics have direct prior art. Report correctness independently of message volume, and distinguish our fixed small-team pre-task intervention from scalable algorithmic coordination. Role-free tasks may provide a transfer comparison after license/method review. |
| **L10 — Madmoun & Lahlou (2026), Communication Enables Cooperation in LLM Agents.** EACL 2026 short-paper proceedings, pp. 307–321; DOI `10.18653/v1/2026.eacl-short.23`. Publisher metadata and abstract inspected. | A one-word cheap-talk channel is tested in a four-player Stag Hunt; a separate curriculum comparison examines cooperation in repeated social dilemmas. The authors warn that prior game experience can teach strategically pessimistic expectations. | Direct communication and preparatory experience already influence cooperation. Same-vignette informal/formal controls should check what coordination rules or expectations were learned, not just friendliness. The abstract does not establish a test of our pre-task work-adjacent reciprocal conversation. Do not borrow its effects for power planning. |
| **L11 — Zhang et al. (2024), Exploring Collaboration Mechanisms for LLM Agents: A Social Psychology View.** ACL 2024 long paper, pp. 14544–14607; DOI `10.18653/v1/2024.acl-long.782`. Publisher metadata and abstract inspected. | Four prompted societies combine easy-going/overconfident traits with debate/reflection, evaluating benchmark performance and token efficiency. The authors interpret patterns using conformity and consensus theories. | Socially framed prompting and reflection/debate are not new. Inspect exact prompts for overlap with our instructions about uncertainty, questioning and preferences. Treat behavior labels as operational measures, not evidence that agents possess human psychological states. |
| **L12 — Eichhorn et al. (2026), Frontier LLM Agents Voluntarily Communicate (Similar to Human Social Learning).** Author preprint, `arXiv:2611.35556`, submitted 26 November 2026; peer-reviewed publication not verified. Primary arXiv indexed abstract inspected after direct retrieval failed. | Five copies of a model fit hidden functions in private workspaces with shared communication opportunities. The study varies query budget and overlap in peers' information to examine when agents communicate voluntarily. | Communication can respond to instrumental information value and task difficulty. Distinguish within-task social learning from conversation before fresh private evidence. Measure information availability and resources alongside outcomes; no full-method or causal-effect claim is inferred from this abstract. |

## L1 follow-up: pinned methods and artifact comparison

**Coverage:** inspected author manuscript `arXiv:2505.11556v4` (13 May 2026),
§§3–6 and Appendices A.2–A.4, in HTML and PDF; page numbers below are the PDF's
printed pages. The publisher PDF remained inaccessible, so equivalence to the
published version is unverified. The publisher-linked repository was read at
`3be6ca16973e4fb751ffc0dfb7eb11f2d28335d1` (6 May 2026). No artifact was executed.

**Paper methods:** Hidden/Full Profile controls vary information available before
discussion (§3.1, pp. 3–4). GPT-4.1 filters generated tasks by pre-discussion
accuracy (§4.2, pp. 4–5). Cooperation/conflict prompts, dissent, forced disclosure
and summarization are tested (§§6.1–6.3, pp. 7–9). The §6.4 protocol uses two
exchange rounds with 1–2 task facts and a challenge, then evidence/uncertainty
summary and voting: 18 tasks, five runs each, four agents, three models (p. 9).
Average-agent and strict-majority correctness are distinct (Appendix A.2, p. 15).
No matching pre-task informal/formal contrast was identified in these methods. [L1]

| Pinned artifact inspected | Concrete method and comparison consequence |
| --- | --- |
| [`simulator.py`](https://github.com/Yassellee/HiddenBench_ICML/blob/3be6ca16973e4fb751ffc0dfb7eb11f2d28335d1/src/hiddenbench/simulator.py): `instantiate_agents`, `run_scenario`, `run_evaluation`, `AgentState.vote` | Fresh agents are created for each task/run. The default is 15 sequential rounds; later speakers can see earlier speakers' updated messages. Initial votes and rationales are fed into the first discussion turn. Histories accumulate; the final voting prompt defaults to last-round messages in addition to history. Invalid votes can trigger up to three generations before an exception. Our repeated-team memory, speaker order, initial commitment and invalid-output rules therefore need their own explicit specification. |
| [`metrics.py`](https://github.com/Yassellee/HiddenBench_ICML/blob/3be6ca16973e4fb751ffc0dfb7eb11f2d28335d1/src/hiddenbench/metrics.py): `score_results`, `_majority_accuracy`, `_sem` | The scorer averages run-level correctness fractions and computes SEM across runs; it does not cluster by task or team. Strict-majority correctness requires more than half correct. The simulator's stored `majority_vote` is instead the most frequent answer, which need not have a strict majority. Do not substitute that field for the scorer or import pooled-run SEM into our repeated-team/block analysis. This code inspection does not verify the original paper's inferential analysis. |
| [`generation.py`](https://github.com/Yassellee/HiddenBench_ICML/blob/3be6ca16973e4fb751ffc0dfb7eb11f2d28335d1/src/hiddenbench/generation.py): `validate_task_candidate` | The default validator averages ten pre-discussion sessions and retains candidates meeting full-profile ≥0.8 and hidden-profile ≤0.2 accuracy. It checks model behavior, not a mechanical proof that every private fact is necessary. This distinction should inform any external transfer-task validation. |
| [`paper_result_validation.md`](https://github.com/Yassellee/HiddenBench_ICML/blob/3be6ca16973e4fb751ffc0dfb7eb11f2d28335d1/docs/paper_result_validation.md) | The authors report that released-result recomputation matches Figure 3's rounded metrics. We read their report; we did not independently reproduce it. The inspected baseline simulator and prompt hooks do not establish reproduction of every ablation; a dedicated §6.4 implementation was not located in the inspected tree. |

**Implication for our design:** retain C/E as a proposed pre-task protocol contrast
before fresh private facts, with matched vignette content and formal work. It may
teach information-sharing strategies; an outcome difference would not identify
warmth or rapport as a mechanism. Preserve repeated-team/block inference rather
than treating agent votes or messages as independent replicates. Our evaluator
intentionally handles tied optima. Current role witnesses establish only a
feasibility-changing subset; they do not prove a role is necessary for every
optimum. This comparison does not propose changing those semantics.

**Version and license declarations:** the pinned repository's [LICENSE](https://github.com/Yassellee/HiddenBench_ICML/blob/3be6ca16973e4fb751ffc0dfb7eb11f2d28335d1/LICENSE)
is MIT, copyright 2026 Yuxuan Li. Both author-hosted Hugging Face dataset cards
declare MIT. The observed benchmark revision is
[`1e3c25b1fd798c6717f4df0463edd3825c8e37f9`](https://huggingface.co/datasets/YuxuanLi1225/HiddenBench/commit/1e3c25b1fd798c6717f4df0463edd3825c8e37f9);
the results revision is
[`d3efe77cd4f06c22250b352d72df49bbdf1da3f5`](https://huggingface.co/datasets/YuxuanLi1225/HiddenBench-results/commit/d3efe77cd4f06c22250b352d72df49bbdf1da3f5).
These establish identifiable versions and declared terms, not upstream rights for
adapted human-study materials or file-level compliance. No task materials were
copied, no models were called, and no effect sizes were borrowed.

## Author-deposited correction and license warning for L2

The authors' **Zenodo v1.0.0 deposit, published 12 November 2026** [D1], states
that corrected data do not match all published poster numbers: model identity and
cell counts differ, and two models' original votes were not parsed. It says the
length-only control matches the poster analysis, but no inferential-statistics
script is included. These are authors' disclosures, not an independent replication
by this project. Do not repeat the poster's numeric findings as reconciled facts.

The deposit declares **CC BY 4.0 for data and MIT for source code**. This verifies
the declared terms, not file-level compliance or analytic correctness. We inspected
the primary record through the search service's indexed text after direct page
retrieval failed; the archive was not downloaded or executed. Any adoption requires
checking the exact files/version, attribution and result lineage. Apart from L1's
declared terms above, other benchmark data/code licenses remain unverified here.
No external task materials were copied into the repository.

## Implications for the proposed controls

The following are methodological judgments based on the overlap above and the
current [project design](../../GOAL.md), not new empirical findings:

1. **C versus E is a protocol contrast.** Matching vignette topics and formal work
   helps, but informal and formal exchanges may still differ in semantics,
   perspective taking, elaboration, or instructions learned. Do not relabel the
   contrast as the causal effect of emotional warmth.
2. **D is exposure plus comprehension.** Its comprehension calls add processing;
   it is not passive reading. Preserve the exact C transcript, document the
   additional processing, and specify missing-yoke handling before collection.
3. **Match and report resources.** Equal call counts and output caps do not ensure
   equal realized tokens, latency, context, or reasoning compute. Measure them;
   keep communication dose separate from benefit. A is a lower-call work-only
   reference, not a fully compute-matched control.
4. **Keep private evidence private until after intervention.** A discussion of
   current facts would be extra task solving. Freeze history/truncation rules and
   inspect role isolation so that repeated cases do not introduce unequal memory.
5. **Separate sharing, integration and correctness.** Evidence appearing in a
   transcript or cited by a coordinator is not proof it changed the decision.
   Validate the process rubric independently of the exact final-score evaluator.
6. **Retain invalid decisions and infrastructure errors separately.** A corrected
   parser is a versioned measurement change. Preserve original records and do not
   hide failed decisions with repeated model sampling or fabricated outcomes.

## What remains before BTT-002 can be complete

- Read full methods, prompts and appendices for L3–L12; map which controls,
  budgets, memory rules and outcome measures they already test. L1's inspected
  methods and pinned code now support the comparison above; exact ablation
  prompts, run provenance, published-version equivalence and statistical
  reproduction remain unverified. L2 was read in full, but its released runs need
  independent reconciliation if used numerically.
- Extend the targeted search beyond proposal seeds and this first small-talk
  search; record inclusion/exclusion decisions. This file is not evidence that no
  closer paper exists. Retrieve the original human hidden-profile sources too.
- Audit file-level and upstream rights for any chosen external benchmark at the
  exact repository/data revision; L1's declared MIT terms do not complete that
  audit. Decide with the researchers whether to use an external transfer task;
  the synthetic generator does not automatically establish external validity.
- Have Tanush and Dr. Gao review construct wording, sufficient controls,
  sociotechnical relevance, and ethics. Then approve a defensible gap statement
  and venue fit. No protocol or hypothesis has been amended by this file.

## Primary source register

All checks below are dated **2026-12-08**. Links are primary papers or the
authors'/publishers' records; search-result commentary by third parties was not
used as evidence.

- **L1:** [PMLR publisher record and abstract](https://proceedings.mlr.press/v306/li26ej.html).
  Authors: Yuxuan Li, Aoi Naito, Hirokazu Shirado.
  Full title: *Systematic Failures in Collective Reasoning under Distributed
  Information in Multi-Agent LLMs*.
  [Author manuscript v4 record](https://arxiv.org/abs/2505.11556v4),
  [HTML](https://arxiv.org/html/2505.11556v4),
  [PDF](https://arxiv.org/pdf/2505.11556v4).
  [Publisher-linked artifact at the inspected commit](https://github.com/Yassellee/HiddenBench_ICML/tree/3be6ca16973e4fb751ffc0dfb7eb11f2d28335d1).
  [Benchmark dataset card](https://huggingface.co/datasets/YuxuanLi1225/HiddenBench)
  and [results card](https://huggingface.co/datasets/YuxuanLi1225/HiddenBench-results);
  exact file links, observed revisions and license scope are recorded above.
- **L2:** [DOI](https://doi.org/10.1145/3785651.3831525);
  [full ACM production HTML](https://camps.aptaracorp.com/ACM_PMS/PMS/ACM/CSCWCOMPANION26/87/a47d7633-8983-11f1-b513-16ffd757ba29/OUT/cscwcompanion26-87.html).
  Authors: Carlos Toxtli, Manuel Delaflor. This is a Companion paper, not a PACM HCI
  full journal paper.
- **L3:** [Nature publisher record](https://www.nature.com/articles/s41562-025-02172-y).
  Authors: Elif Akata, Lion Schulz, Julian Coda-Forno, Seong Joon Oh, Matthias
  Bethge, Eric Schulz. Direct retrieval failed; the publisher's indexed abstract
  and article passage supported the limited summary above.
- **L4:** [ACL Anthology paper record](https://aclanthology.org/2025.acl-long.421/).
  Authors: Kunlun Zhu, Hongyi Du, Zhaochen Hong, Xiaocheng Yang, Shuyi Guo, Zhe Wang,
  Zhenhailong Wang, Cheng Qian, Xiangru Tang, Heng Ji, Jiaxuan You.
- **L5:** [PMLR publisher record](https://proceedings.mlr.press/v306/qian26c.html).
  Authors: Hong Qian, Yuanhao Liu, Zihan Zhou, Zongbao Zhang, Hanjie Ge, Haotian
  Shi, Liang Dou, Xiangfeng Wang, Jing-Wen Yang, Aimin Zhou.
- **L6:** [Versioned author preprint](https://arxiv.org/abs/2608.20564v1).
  Full title: *Consilience: Conformally Calibrated Communication Control for
  Hidden-Profile Multi-Agent Reasoning*. Authors: Abhijith Babu, Ramneet Kaur,
  Vishal Pramanik, Olivera Kotevska, Nathaniel D. Bastian, Susmit Jha, Sunny Raj,
  Yanzhao Wu, Sumit Kumar Jha, Anirban Roy.
- **L7:** [Publisher DOI](https://doi.org/10.5465/amj.2018.1474);
  [Rutgers author/institution record and abstract](https://www.researchwithrutgers.org/en/publications/office-chitchat-as-a-social-ritual-the-uplifting-yet-distracting-/).
  Full title: *Office Chitchat as a Social Ritual: The Uplifting Yet Distracting
  Effects of Daily Small Talk at Work*.
- **L8:** [Versioned author preprint](https://arxiv.org/abs/2401.06509v3).
  Full title: *AntEval: Evaluation of Social Interaction Competencies in
  LLM-Driven Agents*. Authors: Yuanzhi Liang, Linchao Zhu, Yi Yang.
- **L9:** [ACL Anthology paper record](https://aclanthology.org/2026.acl-long.1354/).
  Full title: *SILO-BENCH: A Scalable Environment for Evaluating Distributed
  Coordination in Multi-Agent LLM Systems*. Authors: Yuzhe Zhang, Feiran Liu,
  Yi Shan, Xinyi Huang, Xin Yang, Yueqi Zhu, Xuxin Cheng, Cao Liu, Ke Zeng,
  Terry Jingchen Zhang, Wenyuan Jiang.
- **L10:** [ACL Anthology paper record](https://aclanthology.org/2026.eacl-short.23/).
  Full title: *Communication Enables Cooperation in LLM Agents: A Comparison with
  Curriculum-Based Approaches*. Authors: Hachem Madmoun, Salem Lahlou.
- **L11:** [ACL Anthology paper record](https://aclanthology.org/2024.acl-long.782/).
  Authors: Jintian Zhang, Xin Xu, Ningyu Zhang, Ruibo Liu, Bryan Hooi, Shumin Deng.
- **L12:** [Author preprint record](https://arxiv.org/abs/2611.35556).
  Authors: Edward Eichhorn, Mona Schirmer, Colette Baek, Michael Muthukrishna.
  The primary arXiv search result supplied the abstract, author list and submission
  date; direct page retrieval failed. Third-party mirrors were not used.
- **D1:** [Authors' Zenodo dataset record, v1.0.0](https://zenodo.org/records/24179025),
  DOI `10.5281/zenodo.24179025`: corrected-run limitations and declared licenses.


## Focused methods review · 15 December 2026

Search boundary for this pass: pre-task interaction, agreement history, divided
information, endorsement effects and shared boards in language-model groups.
We checked the specified texts below. This is a targeted comparison, not a
systematic review. No task text, benchmark data, transcripts or implementations
were imported. A citation does not convey permission to redistribute materials.

| Work and coverage | What the intervention or measurement actually does | Implication for this experiment |
| --- | --- | --- |
| L8 · Liang, Zhu & Yang, [AntEval v3](https://arxiv.org/pdf/2401.06509v3), §§3–5, pp. 4–7 | Tabletop player roles exchange information or express intentions in a game. Knowledge questions and a GPT-4 summarisation step enter the information metric. The intention metric involves training virtual game masters. The article refers out to supplementary examples. A complete executable prompt bank was not verified. | Conversation itself is assessed. A later objective choice between feasible allocations measures a different endpoint. Do not treat the frequency of small talk or extracted key points as a success measure. |
| L10 · Madmoun & Lahlou, [EACL 2026](https://aclanthology.org/2026.eacl-short.23.pdf), §3, appendices E.2.1–2 and E.7 | A four-player Stag Hunt uses a single-word broadcast, followed by action selection with those signals and game history. A separate curriculum uses lessons from previous stages. | If agents already know their actionable alternatives, pre-play chat could directly signal a solution. Delay both the shortlist and role data. Retain a same-topic formal discussion to control for rehearsal. |
| L11 · Zhang et al., [ACL 2024](https://aclanthology.org/2024.acl-long.782/), §2, App. D.3 Table 5 and App. I | Instructions manipulate persuadability and confidence. Debate invites reconsideration with other answers, whereas reflection rechecks one's own answer. The appendix checks how the role instructions are understood. | Avoid personality prompts and prescriptions to challenge or cooperate. Keep work wording identical. Observe whether a peer note actually changes a decision. |
| L13 · Song et al., [Measuring and Mitigating Rapport Bias of Large Language Models under Multi-Agent Social Interactions](https://openreview.net/pdf/e6a0d312fd4750c5ef3bb6f91ef311e3e9778540.pdf), ICLR 2026, KAIROS construction, steps 1–2 | In quiz histories, peer agreement with the focal model varies from 0% to 100%. Current peer stances are constructed against that model's beliefs. | Prior interactions and misleading peer advice are established research questions. Our distinct manipulation is an actual pre-reveal exchange, followed by independently varied advice and private evidence. Avoid claims of measuring subjective trust. |
| L14 · Ko et al., [ACL 2026](https://aclanthology.org/2026.acl-long.1756/), publisher abstract, DOI 10.18653/v1/2026.acl-long.1756 | Manipulates opposing group size, agent capability, argument length and rhetorical form for a representative decision-maker. | Keep the simulated source, presentation and suggestion template fixed across the two endorsements. A no-endorsement branch estimates whether a note helps or harms relative to an unendorsed choice. |
| L15 · Han & Zhang, [Exploring Advanced LLM Multi-Agent Systems Based on Blackboard Architecture](https://arxiv.org/abs/2507.01701), 2025 preprint abstract | Agents share information through a blackboard. | A board is prior art. Giving it to just one department confounds access to evidence with conversational style. Use the same board in all arms and vary the endorsement separately. |

**L2 follow-up.** The [v1.0.0 deposit](https://zenodo.org/records/24179025)
was read directly on 15 December. It identifies the archive
`hidden-profile-llm-groups-v1.0.0.zip` (listed MD5
`3162b0ecef70c43ac2c1686d87e4fe5b`), original sessions, corrected runs and
a separate length control. The record explicitly flags a model mismatch, count
changes, unparsed votes, missing inference code and an omitted re-vote script.
Declared terms are CC BY 4.0 for data and MIT for code. We did not retrieve the
archive or infer which poster estimates survive. Exclude these estimates from
power and benchmark comparisons. No derivative release is planned.

**Competing explanations.** A team might perform well because the coordinator can
infer the answer from public features, because peers shared evidence, or because
a recommendation happened to be right. On the same shortlist, changing one
private value with the recommendation fixed probes evidence sensitivity.
Reversing the recommendation under unchanged facts probes endorsement sensitivity.
Keeping an unendorsed comparison separates gains on correct advice from damage
on misleading advice. A changed answer alone can also be sampling noise.
Independent repetitions and fixed-case controls are needed before attributing
variation to a mechanism.

**Open comparison.** Screen the full text of the candidate
[Hao et al., arXiv:2606.00820](https://arxiv.org/abs/2606.00820) before making
a priority claim about stance reversals. Its primary full text was unavailable
in this pass. L3–L7, L9 and L12 still need deeper checks. The synthetic,
author-written development fixtures require no third-party benchmark license.
Held-out reuse of HiddenBench or any external task still requires separate
file-level review. Nothing in this review establishes a first result.

## Technical neighbors for the diagnostic · checked 15 December 2026

| Source and reading coverage | Relevant overlap | Consequence |
| --- | --- | --- |
| L16 · Stasser and Titus, [JPSP, 1985](https://doi.org/10.1037/0022-3514.48.6.1467), bibliographic record and abstract | Groups can fail to pool uniquely held information. | Motivate private evidence. Human effects cannot supply a prior effect size for simulated teams. |
| L17 · Amanatidis et al., [AAAI, 2020](https://doi.org/10.1609/aaai.v34i02.5544), abstract | Extra cardinal queries can improve decisions based on ordinal reports. | Neither asking for numbers nor the general insufficiency of rankings is a novelty claim. Our numerical channel concerns four additive, verifiable costs. |
| L18 · Zhu et al., [Findings of ACL, 2026](https://aclanthology.org/2026.findings-acl.1694/), publisher record and abstract | Studies confidence and diversity in multi-agent debate. | A verified cost difference is distinct from a statement of confidence. Preserve the difference in elicitation and coding. |
| L19 · Boutilier et al., [IJCAI, 2005](https://www.cs.toronto.edu/~cebly/Papers/elicConstraintsIJCAI05.pdf), § on the largest-gap rule, p. 4 | Selects the widest uncertain utility parameter for a midpoint query. | The width rule has a close antecedent. Our one exact signed reply closes the interval. Evaluate against each fixed specialist because heterogeneous scales can make the adaptive rule nearly constant. |
| L20 · Lu and Boutilier, [Artificial Intelligence 279, 2020](https://research.google/pubs/preference-elicitation-and-robust-winner-determination-for-single-and-multi-winner-social-choice/), abstract | Robust social choice under partial rankings and query selection. | Do not claim a general elicitation algorithm. The conservative interval certificate ignores correlations and abstains if zero lies inside the summed range. |

The strongest potential contribution is a controlled distinction between following
a teammate and using a changed private fact, paired with an audit of what can be
recovered from the messages. This is a contribution hypothesis. The numerical
benchmarks are transparent software controls. A behavioral claim still requires
model data and a calibrated intervention. The 2005 antecedent was identified
after the follow-up rule was committed, with no change to the analysis.

## Further method checks · 15 December 2026

- **L3.** In the [author-posted article, p. 6](https://hcai-munich.com/pubs/Akata2025Games.pdf),
  the model is prompted to anticipate actions and consequences before choosing.
  The study resets the prompts between repeated games in the human evaluation.
  Partner modeling and cross-task history can be active treatments. Keep case
  histories isolated when testing the effect of preparation.
- **L4.** The [author manuscript, Fig. 3 and p. 4](https://arxiv.org/pdf/2503.01935)
  compares planning prompts and coordination structures. Its group discussion
  shares constraints while forming a task plan. Its evolving planning approach
  retains expectations and compares them with subsequent outcomes. Keep current
  constraints out of preparation and exclude prior task outcomes here. The
  publisher PDF could not be retrieved in this check.
- **L9.** In the [ACL proceedings, §3 and Appendix A](https://aclanthology.org/2026.acl-long.1354.pdf),
  SILO-BENCH partitions local inputs. Messages for directed and broadcast
  protocols become available in the next round. Its shared files permit
  immediate reads after a write. Our sequential workboard lets later speakers
  see earlier posts in a round. Match turn order across preparations, rotate
  the first speaker and log who can read each entry before inferring peer effects.

The [CollabBench publisher PDF](https://raw.githubusercontent.com/mlresearch/v306/main/assets/qian26c/qian26c.pdf),
[author version](https://arxiv.org/pdf/2606.05793),
[Consilience](https://arxiv.org/pdf/2608.20564) and
[voluntary communication](https://arxiv.org/pdf/2611.35556) did not return
full texts in this pass. Keep prior abstract-level qualifications in force.
The additions supersede earlier reading-depth notes only for the specific
sections inspected. No external task, prompts or results were redistributed.
