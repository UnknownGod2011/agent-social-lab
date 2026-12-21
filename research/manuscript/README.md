# Beyond Task Talk · working manuscript

**21 December 2026.** Read the [website manuscript](website-study.md) for the current
research question, methods, analysis and evidence boundaries. Follow its
[protocol](../protocol/website-v1.md) and [verification record](../validation/website-2026-12-21.md).
The manuscript below belongs to the earlier supplier diagnostic. Preserve its
claims and counts separately. This public draft contains no website-team model observations.
Codex assisted with the website protocol, code, automated verification, related
work screening and plan text. Researchers retain responsibility for validation,
authorship, disclosure and the decision to submit.

[Read the source](paper.tex) for **When preferences stay fixed but the best
decision changes**. This eight-page working draft presents three synthetic
development panels, one reanalysis and a prospective experiment. It has no
new model observations. It is neither a formatted submission nor an accepted
paper. The title and framing remain subject to coauthor review.

From this directory, use pdfLaTeX twice with a standard TeX Live installation
including Latin Modern, TikZ and the packages in the preamble. Use an empty
output directory to keep generated files outside the source tree.

```sh
mkdir -p /tmp/btt-paper
pdflatex -halt-on-error -output-directory=/tmp/btt-paper paper.tex
pdflatex -halt-on-error -output-directory=/tmp/btt-paper paper.tex
```

## Claim-to-artifact map

| Manuscript | Evidence | Scope |
| --- | --- | --- |
| §1, Table 1 | [Four exported examples](../../web/src/board-demo.json), fourth card, [exporter](../../scripts/audit_board.py) | Lot 5 at supplier 3, operations. Both options remain feasible. The UI uses one-based labels. |
| §2, references | [Methods and reading depth](../literature/closest-work.md), [case generator](../../engine/board/pairs.py), [objective](../../engine/procurement_v2.py) | Verify cited claims against the primary works and resolve remaining overlaps before submission. No priority claim. |
| §3, Table 2 | [First panel](../validation/board-audit-2026-12-15.json) | Conditional mathematical ceiling and software rules over 128 selected pairs. |
| §4, Figure 1 and Table 3 | [Prospective rule](../protocol/board-precision-v1.md), [panel](../validation/board-precision-2026-12-15.json), [sensitivity](../validation/board-sensitivity-2026-12-15.json) | Same 192 pairs under two scales. The second scale was introduced after seeing results. |
| §5, Table 4 | [One question protocol](../protocol/board-clarification-v1.md), [160 new pairs](../validation/board-clarification-2026-12-15.json), [decoder](../../scripts/board_clarification.py) | Sound guarantees under truthful integer differences, and a separate forced midpoint decision. |
| §§6–7, Table 5 | [Five preparations](../../engine/board/protocol.py), [estimator](../../engine/board/measure.py), [negative controls](../../scripts/rehearse_board.py) | Proposed model experiment and tested scripted execution. No behavioral inference. |
| §8 | [Audit and unresolved requirements](../validation/board-2026-12-15.md), [opportunities](../opportunities.md) | Scope, disclosure, ethics, deployment and publication limits. |

[Regression checks](../../tests/test_board_artifacts.py) compare table entries,
the curve, comparison denominators and selected statements with the aggregates.
Run the full commands in the audit record before updating them. A rewritten
narrative always needs human verification even when these tests pass.

## AI assistance and author review

On 15 December 2026, Codex assisted with literature search and synthesis,
experimental and interface design, implementation, debugging, arithmetic
checks, writing and typesetting. Another automated reviewer independently
checked the software arithmetic and flagged controls and scale sensitivity.
This is internal verification. Human review and external peer review remain
outstanding. No generated quotations or model responses are offered as empirical
observations. Keep the disclosure current for the chosen venue.

Before any submission, the authors should agree on the research claim and
pilot, verify citations and reuse permissions, inspect all analyses and
unfavorable comparisons, decide authorship, establish the ethics determination,
check anonymization, and approve the final text. Keep the original proposal
and old calibration data separate. If no model cohort is ultimately run, remove
all behavioral implications and reassess the narrower contribution on its merits.
