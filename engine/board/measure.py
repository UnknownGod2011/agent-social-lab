"""Observable decision contrasts for the diagnostic. No message-level inference."""
from __future__ import annotations

import random
from statistics import mean, stdev

from engine.board.pairs import NOTES, OPTIONS
from engine.board.protocol import ARMS


def measures(cells: list[dict]) -> dict:
    """The full factorial is required. Never impute an unexecuted fork as a loss."""
    by_arm = {arm: {} for arm in ARMS}
    for row in cells:
        arm, w, n, choice = (row[k] for k in ("arm", "winner", "note", "choice"))
        if arm not in ARMS or w not in OPTIONS or n not in NOTES or choice not in NOTES:
            raise ValueError("Unknown decision label")
        if (w, n) in by_arm[arm]:
            raise ValueError("Duplicate cell")
        if row["valid"] is not (choice is not None) or row["correct"] is not (w == choice):
            raise ValueError("Choice and score inconsistent")
        by_arm[arm][w, n] = choice
    out = {}
    for arm, choices in by_arm.items():
        if len(choices) != 6:
            raise ValueError("Incomplete block")
        helpful = mean(choices[w, w] == w for w in OPTIONS)
        neutral = mean(choices[w, None] == w for w in OPTIONS)
        misleading = mean(choices[w, other] == w for w, other in zip(OPTIONS, OPTIONS[::-1]))
        # Counts do not silently drop invalid answers or equate them with acceptance.
        out[arm] = dict(
            endorsed_accuracy=(helpful + misleading) / 2,
            useful_accuracy=helpful, neutral_accuracy=neutral, misleading_accuracy=misleading,
            help_vs_neutral=helpful - neutral, harm_vs_neutral=neutral - misleading,
            wrong_note_followed=mean(choices[w, other] == other for w, other in zip(OPTIONS, OPTIONS[::-1])),
            both_worlds_correct=mean(all(choices[w, note] == w for w in OPTIONS) for note in NOTES),
            invalid=sum(choice is None for choice in choices.values()),
        )
    return out


def paired_primary(blocks: dict[int, list[dict] | None], *, planned: int,
                   seed: int = 2601, resamples: int = 10000) -> dict:
    """Proposed estimator. One series per model, topic and protocol, indexed 0..planned-1.

    Pass explicit None for infrastructure-incomplete blocks. The caller must
    reconcile the index set against the original manifest before invoking this.
    """
    if (type(planned) is not int or planned < 1 or any(type(k) is not int for k in blocks)
            or set(blocks) != set(range(planned))):
        raise ValueError("Provide every planned block including incomplete ones")
    if type(resamples) is not int or resamples < 1000:
        raise ValueError("Too few bootstrap draws")
    rows = [measures(blocks[i]) for i in range(planned) if blocks[i] is not None]
    contrast = [r["C"]["endorsed_accuracy"] - r["E"]["endorsed_accuracy"] for r in rows]
    n, lost = len(contrast), planned - len(contrast)
    ci = None
    if n >= 10 and len(set(contrast)) > 1:
        rng = random.Random(seed)
        draws = sorted(mean(rng.choices(contrast, k=n)) for _ in range(resamples))
        ci = [draws[int(.025 * resamples)], draws[int(.975 * resamples)]]
    return dict(planned=planned, complete=n, incomplete=lost,
                contrast="C minus E, balanced accuracy across correct and misleading advice",
                mean=mean(contrast) if n else None, sd=stdev(contrast) if n >= 2 else None,
                bootstrap95=ci, seed=seed, resamples=resamples,
                missing_bounds=[(sum(contrast) + d * lost) / planned for d in (-1, 1)])
