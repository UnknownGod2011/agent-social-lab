# Which specialist should get one follow-up?

Prospective software audit, designed **after** both precision checks on 192
pairs. Do not use this panel for a later model pilot or infer anything about
human or model behavior from it. Commit the analysis rule before generating
these cases.

## Decision and information budget

Use feasible-pairs.1, development seed 128973461 and indices 0 through 159.
Include both versions of all 160 pairs, balancing the four owners and both
generator strata. Abort on any missing pair, repeated case, disagreement
between solvers, incorrect certificate or violation of a public bound.
Keep the expected winner, fact, version, owner and other version's messages
outside the decoder. Each case is solved on its own.

Each specialist reports the sign (including ties) and **two** bits for the
magnitude of X cost minus Y cost. Use the public plan-specific bounds below
for both encodings from board-precision-v1. Decode each message into the
smallest and largest signed integers compatible with it. Sum the four lower
and four upper endpoints. An upper sum below zero certifies X, a lower sum
above zero certifies Y. Otherwise abstain. This conservative rule treats
the four intervals as a box and never uses feasibility to narrow it.

For each case allow one extra request. Ask the specialist whose interval
is widest for its exact signed difference. Ties use the fixed role order
finance, logistics, quality, operations. Choose the recipient using only the
four intervals. The sign is already known. Reserve two address bits and
eleven magnitude bits even for a fixed role or an already solved case.
Collapse the recipient's interval and repeat the certificate test. Under a
forced choice, choose by the midpoint of the summed interval, breaking exact
midpoint ties toward X. Also report the alternative tie rule toward Y.

## Comparators and reporting

The focal comparison is the number of versions certified after asking the
widest interval specialist versus the expectation under uniform random
selection of one specialist, **using the logarithmic code**. Average over
all four actual responses for the random baseline, removing Monte Carlo
variation. Report counts for each fixed specialist, both encodings, and
the unqueried board. Give the number of versions for which at least one
recipient could certify a winner as a hindsight bound. A hindsight selector
is unavailable at decision time. Give forced-choice counts, both directions
of discordance against each fixed recipient, width-rule recipient frequencies,
zero-error checks, number of collisions and input hash. Report every result
even if choosing a fixed role wins. No tuning or population claims.

## Public ranges

Let h be the number of differing lots. Bound shipping by 35h, quality by
55h and disruption by 60h. For finance, bound X minus Y by 140h plus 60 for
each supplier used only by X, 35 for each used only by Y, and 45 for each
shared supplier with greater total quantity in Y. Reverse X and Y and
take the larger bound. Quotes on identical assignments and shared fixed
fees cancel. An exclusive supplier can contribute at most its 60 fee and
at least its 10 fee less 45 discount. A shared discount can increase X
minus Y only if Y has more quantity. This scale was chosen after inspecting
the preceding panel. It is fixed prospectively on this new panel.
