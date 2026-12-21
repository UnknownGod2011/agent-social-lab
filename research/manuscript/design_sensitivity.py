"""Offline planning only. Print the tables for power.md with no case data or API calls."""
from collections import defaultdict
from itertools import accumulate, product
from math import comb, isclose, sqrt
from random import Random

SEED = 20261221
DATASETS = 10_000
# Student t quantiles at .975 with n - 1 degrees of freedom
CRITICAL = {18: 2.109815578, 32: 2.039513446, 71: 1.994437112, 144: 1.976692198}
TARGETS = (-10, 0, 10)  # percentage points
SCENARIOS = ("Complete", "Balanced", "Concentrated")
WORKFLOWS = 5
READY = 0.93
SCALE = 100 / (WORKFLOWS * 2 * 2)  # two briefs, two replications

# Joint distribution of the lowest and highest possible signed pass counts.
Law = dict[tuple[int, int], float]


def combine(a: Law, b: Law) -> Law:
    """Add two conditionally independent outcomes, retaining their joint bounds."""
    total = defaultdict(float)
    for (lo, hi), weight in a.items():
        for (x, y), mass in b.items():
            total[lo + x, hi + y] += weight * mass
    return total


def mix(laws: list[Law]) -> Law:
    total = defaultdict(float)
    for law in laws:
        for bounds, mass in law.items():
            total[bounds] += mass / len(laws)
    return total


def team(mean: float, sign: int, missing: float) -> Law:
    """All workflows share one prerequisite and one team-level probability shift."""
    law = defaultdict(float)
    for shift in (-0.08, 0.08):
        p = mean / READY + shift
        assert 0 < p < 1
        for k in range(WORKFLOWS + 1):
            mass = comb(WORKFLOWS, k) * p**k * (1 - p)**(WORKFLOWS - k)
            law[sign * k, sign * k] += (1 - missing) * READY * mass / 2
    law[0, 0] += (1 - missing) * (1 - READY)
    if missing:
        law[(-WORKFLOWS, 0) if sign < 0 else (0, WORKFLOWS)] += missing
    return law


def family(target: int, spread: int, scenario: str) -> Law:
    """Integrate the finite latent variables in order, preserving the matched design."""
    assert scenario in SCENARIOS
    families = []
    for difficulty, offset in product((-0.06, 0.06), (-spread, spread)):
        interaction = (target + offset) / 100
        briefs = []
        for brief in (-0.04, 0.04):
            base = 0.52 + difficulty + brief
            loss = 0.02 if scenario == "Balanced" else 0
            cs_loss = 0.16 if scenario == "Concentrated" and difficulty < 0 else loss
            split = combine(team(base - 0.04 + interaction / 2, 1, cs_loss),
                            team(base - 0.04 - interaction / 2, -1, loss))
            shared = combine(team(base + 0.04, -1, loss), team(base + 0.04, 1, loss))
            draw = combine(split, shared)
            briefs.append(combine(draw, draw))  # same difficulty, fresh teams
        one_brief = mix(briefs)
        families.append(combine(one_brief, one_brief))  # independent brief difficulties
    law = mix(families)
    assert isclose(sum(law.values()), 1)
    assert all(-200 <= a * SCALE <= b * SCALE <= 200 and p > 0 for (a, b), p in law.items())
    lower = sum(a * SCALE * p for (a, _), p in law.items())
    upper = sum(b * SCALE * p for (_, b), p in law.items())
    # Closed-form endpoint expectations, independent of the distribution calculation.
    expected = {"Complete": target, "Balanced": 0.98 * target - 4,
                "Concentrated": target - 8 * (0.42 + target / 200)}
    assert isclose(lower, expected[scenario], abs_tol=1e-9)
    assert isclose(upper - lower, 0 if scenario == "Complete" else 8, abs_tol=1e-9)
    return law


def simulate(law: Law, target: int, seed: int) -> dict[int, tuple[int, int]]:
    # Prefixes share draws across sample sizes. Each dataset starts afresh.
    choose = Random(seed).choices
    outcomes = sorted(law)
    weights = list(accumulate(law[outcome] for outcome in outcomes))
    exclude = dict.fromkeys(CRITICAL, 0)
    cover = dict.fromkeys(CRITICAL, 0)
    for _ in range(DATASETS):
        sample = choose(outcomes, cum_weights=weights, k=max(CRITICAL))
        # Running sums and sums of squares of the lower and upper endpoints.
        a = aa = b = bb = previous = 0
        for n, critical in CRITICAL.items():
            for x, y in sample[previous:n]:
                a += x
                aa += x * x
                b += y
                bb += y * y
            previous = n
            lo = (a - critical * sqrt((n * aa - a * a) / (n - 1))) * SCALE / n
            hi = (b + critical * sqrt((n * bb - b * b) / (n - 1))) * SCALE / n
            exclude[n] += lo > 0 or hi < 0
            cover[n] += lo <= target <= hi
    return {n: (exclude[n], cover[n]) for n in CRITICAL}


def main():
    print("Hypothetical design sensitivity only. All rates are percentages.")
    for spread in (4, 30):
        print(f"\n### Family interaction deviations of ±{spread} points\n")
        print("| Observation | Families | False positive | Power at −10 | Power at +10 | Cover 0 | Cover −10 | Cover +10 |")
        print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
        for i, scenario in enumerate(SCENARIOS):
            runs = {}
            for target in TARGETS:
                seed = SEED + spread * 1000 + i * 100 + target
                runs[target] = simulate(family(target, spread, scenario), target, seed)
            for n in CRITICAL:
                counts = [runs[t][n][k] for k in (0, 1) for t in (0, -10, 10)]
                values = " | ".join(f"{100 * x / DATASETS:.2f}" for x in counts)
                print(f"| {scenario} | {n} | {values} |")


if __name__ == "__main__":
    main()
