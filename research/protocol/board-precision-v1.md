# How much information can a board lose?

This is a prospective **software benchmark**, designed after the 128 development
pairs but before generating this separate panel. This Git checkpoint is an
analysis commitment for a diagnostic, not registration of the model study.

Run `python scripts/board_precision.py` on the fixed development seed 86540971,
indices 0 through 191 in order. The 192 pairs balance the four owners and both
generator settings. Include every pair. A search failure, repeated case or
reference disagreement stops the run and requires disclosure. No agent
outputs or model choices enter construction.

Each specialist sends the sign (including ties) of its plan X minus plan Y cost
and k extra bits of magnitude. The sign is always sent. Compare codes at
k = 0, 1, 2, 3, 4 per specialist. Exact signed integers supply the limiting
check. The field support sets a public upper bound M on the absolute difference
for each role. Costs are synthetic integers. For nonzero magnitude d and
B = 2^k, use these two fixed encodings.

- Linear bins use floor((d − 1) B / M).
- Logarithmic bins use floor(B log(d) / log(M + 1)). Compare integer powers
  exactly at boundaries. A tie receives its own sign and zero magnitude code.

The outcome is a **collision**. The four ordered messages are identical across
the two versions despite opposite unique optima. Given only the same public
information, same fixed advisory card and this code, a deterministic decision
rule must fail in at least one version of every colliding pair. A randomized
rule with the same choice probabilities in both versions incurs at least one
expected error across that pair. Distinct codes are necessary for perfect
discrimination on a pair. They need not suffice for a decoder to find the winner.

The focal comparison is the paired collision count for the two encodings at
**two extra bits per role**. Report both denominators, both directional
discordances and all remaining resolutions, including worse performance.
Break down by role. Interpret as finite-panel counts under this selection
mechanism, without p-values, population claims, or extrapolation to tokens,
LLM behavior or ordinary purchasing. No optimized thresholds or model training.
