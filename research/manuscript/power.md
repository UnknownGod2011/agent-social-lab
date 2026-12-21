# How many independent tasks might a style comparison need?

**Planning simulation · 21 December 2026.** Every probability and effect below
is an assumption. No team output, model usage or private record entered this
calculation. The code makes no API calls. The values do not establish an
agent effect, estimate the variance of real tasks or authorize a study.

## Main implication

At a hypothetical 10 percentage point effect and complete measurement, 71
independent template families gave about 87% power with modest variation in
the effect across families. Under strong variation, the same design gave
about 54%. Even 144 families fell short of 80% in **every** modeled outage
scenario under conservative inference. Missing values make a particularly
large difference because the contrast combines four cells.

Complete-data false-positive rates ranged from 5.01% to 5.27%. Coverage
across generating values ranged from 94.57% to 95.34%. The outage envelopes
covered more often and excluded zero less often. Increasing the sample
alone cannot remove uncertainty about missing outcomes.

A six-brief pilot across three families can probe feasibility and measurement
loss. It cannot tightly estimate variation across unrelated applications.
Before choosing a study size, justify a meaningful effect with domain experts,
estimate measurement loss on fresh tasks, define what makes families independent
and assess the cost of authoring and validating them. If resources permit only
a small fixed task set, limit the claim to those tasks.

## Design and estimand

We follow the simulation reporting framework of
[Morris, White and Crowther](https://arxiv.org/abs/1712.03198). The target is
the family-average interaction in percentage points,
`(C split − D split) − (C shared − D shared)`. C and D discuss the same
feedback question in casual and formal language. The alternatives are −10
and +10. The null is zero. In this illustration, a 10-point effect is a
difference of half a workflow on average out of five, entirely in the
split setting. This is one possible pattern for the same interaction.

Each family contributes two distinct briefs. For each brief, each cell has
two independent team builds conditional on task characteristics. The
simulation needs the four C/D cells only. Planning counts include A and B
and follow the [full factorial schedule](../protocol/website-v1.md), with
176 scheduled calls per eight-team block. They assume no retries.

| Independent families | Briefs | C/D builds | Full A–D builds | Full scheduled calls |
| ---: | ---: | ---: | ---: | ---: |
| 18 | 36 | 288 | 576 | 12,672 |
| 32 | 64 | 512 | 1,024 | 22,528 |
| 71 | 142 | 1,136 | 2,272 | 49,984 |
| 144 | 288 | 2,304 | 4,608 | 101,376 |

### Hypothetical data generation

Each ± choice below is independent and equiprobable at the stated level.
The two briefs in a family inherit the same family shifts. Every cell within
a brief shares its difficulty. Scores take values 0, 20, 40, 60, 80 or 100.

1. Set baseline success `b = .52 + family shift (±.06) + brief shift (±.04)`.
   Independently draw the family's interaction `d = target + offset` in
   proportions. Use offsets ±.04 or ±.30. In the latter case the family
   variation exceeds the target and effects can reverse across tasks.
2. Set marginal workflow probabilities `m` for C and D in shared to
   `b + .04`. Use `b − .04 + d/2` for C split and `b − .04 − d/2` for D split.
   The conditional interaction is exactly `d`.
3. For each team, an application prerequisite succeeds with probability
   `g = .93`. Failure gives zero passes across all five workflows. Given
   success, use one team-specific `p = m/g ± .08` for five Bernoulli checks.
   The shared prerequisite and shared probability create correlated outcomes.
   Averaging over both gives mean `m` without clipping. A missing assessment
   is distinct from an application failure.
4. **Complete** observes every score. **Balanced** independently loses 2%
   of team assessments in each cell. **Concentrated** loses 16% of C-split
   assessments in harder families (−.06 shift) only. This also loses 2% of
   the four-cell measurements in expectation. Losses are independent given
   family and cell. These stylized patterns probe vulnerability to missing
   measurements, including missingness related to task difficulty.

The complete-data family SD at the null is 26.76 or 39.80 points for the
two offset sizes. These SDs include both between-family variation and finite
team sampling. For a cross-check, the conditional team variance in proportions
is `m/5 + (4/(5g) − 1)m² + 4g(.08)²/5`. Average it over task characteristics,
sum over the four cells, divide by four builds per cell per family and
add the variance of `d`.

## Inference and checks

Average the four paired contrasts per family. With complete data, use a
two-sided 95% Student interval across independent family means with
[`n − 1` degrees of freedom](https://www.itl.nist.gov/div898/handbook/eda/section3/eda3672.htm).
For lost assessments, allow each missing score its entire 0–100 range.
The lower endpoint puts zero in positive terms and 100 in negative terms.
Reverse these assignments for the upper endpoint. The expected gap is eight
points under either loss model. For a true zero interaction, the expected
bounds are [−4, 4] with balanced losses and [−3.36, 4.64] with concentrated
losses.

Extend each sample endpoint outward by the .975 t quantile times its own
family-level standard error. This conservative envelope budgets 2.5% error
per side. It is approximate with finite, discrete data. We report coverage
of the **true scalar interaction**. [Imbens and Manski](https://ifs.org.uk/journals/confidence-intervals-partially-identified-parameters)
explain the distinction between covering a parameter and covering its entire
identification region. We use a simple two-endpoint rule here without their
more refined calibration. Lower rejection rates with missing data reflect
this conservative rule as well as data loss.

For each sample, exclude zero only when the whole interval lies on one side
of zero. The false-positive rate is the proportion excluding zero at the
null. Power is the same proportion at each alternative. Coverage is the
proportion containing the generating target. Each proportion has Monte Carlo
standard error `sqrt(q(1−q)/10,000)` for observed fraction `q`, at most
0.50 percentage points and about 0.22 points near 5%. Differences of tenths
of a point should be read with that uncertainty in mind.

## Reproduction

From the repository root, run the [standard-library script](design_sensitivity.py)
with CPython 3.12.6. It prints all rows in the tables below.

```sh
python -I -B -X utf8 research/manuscript/design_sensitivity.py
```

The script integrates the discrete latent choices into a joint distribution
of each family's lower and upper signed counts before sampling. It checks
probability mass, legal probabilities, endpoint expectations and bounds.
Each combination of interaction spread, observation model and target uses
10,000 independent datasets of 144 families. The smaller designs use prefixes
of those datasets. This yields 72 configurations from 18 random streams.
Comparisons across sizes share samples. Seeds are
`20261221 + 1000 × spread + 100 × observation index + target` with spread
4 or 30, index 0, 1 or 2 in table order, and target −10, 0 or 10.

The constants in the script are t quantiles for 17, 31, 70 and 143 degrees
of freedom. Evaluating the central t probabilities by integrating
`cos(θ)^(df−1)` from 0 to `atan(t/√df)` and dividing by the integral from 0
to π/2 reproduced .95 within 0.000000001 for all four. The first three
also agree at three decimals with the linked NIST table.

Hypothetical design sensitivity only. All rates are percentages.

### Family interaction deviations of ±4 points

| Observation | Families | False positive | Power at −10 | Power at +10 | Cover 0 | Cover −10 | Cover +10 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Complete | 18 | 5.16 | 32.30 | 32.80 | 94.84 | 94.57 | 94.71 |
| Complete | 32 | 5.16 | 54.28 | 53.54 | 94.84 | 95.04 | 94.88 |
| Complete | 71 | 5.01 | 87.97 | 87.03 | 94.99 | 95.10 | 94.91 |
| Complete | 144 | 5.13 | 99.26 | 99.40 | 94.87 | 94.89 | 95.15 |
| Balanced | 18 | 1.00 | 13.29 | 13.38 | 99.00 | 98.90 | 99.03 |
| Balanced | 32 | 0.71 | 20.48 | 20.77 | 99.29 | 99.40 | 99.41 |
| Balanced | 71 | 0.14 | 41.90 | 41.31 | 99.86 | 99.88 | 99.86 |
| Balanced | 144 | 0.05 | 70.93 | 71.05 | 99.95 | 99.95 | 99.97 |
| Concentrated | 18 | 1.25 | 10.73 | 14.13 | 98.75 | 98.37 | 98.75 |
| Concentrated | 32 | 0.40 | 16.01 | 24.04 | 99.60 | 99.29 | 99.41 |
| Concentrated | 71 | 0.16 | 31.51 | 47.78 | 99.84 | 99.70 | 99.82 |
| Concentrated | 144 | 0.07 | 55.79 | 77.38 | 99.93 | 99.93 | 99.99 |

### Family interaction deviations of ±30 points

| Observation | Families | False positive | Power at −10 | Power at +10 | Cover 0 | Cover −10 | Cover +10 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Complete | 18 | 5.27 | 16.87 | 17.02 | 94.73 | 95.34 | 94.80 |
| Complete | 32 | 5.18 | 27.37 | 27.15 | 94.82 | 95.17 | 95.02 |
| Complete | 71 | 5.19 | 54.68 | 53.96 | 94.81 | 95.06 | 94.97 |
| Complete | 144 | 5.04 | 84.73 | 85.13 | 94.96 | 94.74 | 94.84 |
| Balanced | 18 | 2.00 | 8.17 | 8.16 | 98.00 | 98.07 | 98.29 |
| Balanced | 32 | 1.28 | 11.79 | 11.82 | 98.72 | 98.73 | 98.76 |
| Balanced | 71 | 0.51 | 23.11 | 21.47 | 99.49 | 99.44 | 99.45 |
| Balanced | 144 | 0.18 | 40.87 | 40.24 | 99.82 | 99.83 | 99.86 |
| Concentrated | 18 | 1.85 | 7.06 | 8.94 | 98.15 | 97.98 | 98.28 |
| Concentrated | 32 | 1.31 | 9.63 | 13.28 | 98.69 | 98.83 | 98.66 |
| Concentrated | 71 | 0.67 | 17.20 | 25.34 | 99.33 | 99.42 | 99.61 |
| Concentrated | 144 | 0.26 | 30.77 | 47.14 | 99.74 | 99.79 | 99.84 |

## Limits

Five checks per build, two levels of each latent shift, a common prerequisite
and change effects confined to split delivery simplify real projects. A model
version change, correlated provider interruptions across families, grading
errors, task selection, unequal workflow counts or different baseline risks
could change the result. The calculation leaves the secondary policy tests,
multiple model replications and assumptions for partially observed workflows
open. Revisit these choices and register the analysis before confirmatory work.
