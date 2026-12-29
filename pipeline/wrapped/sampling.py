"""Pick a spread of photos: a few per month, on different days, repeatable by seed."""
from __future__ import annotations

import random
from collections import defaultdict

from .metadata import Photo


def sample(photos: list[Photo], use_all_up_to: int, per_month: int, seed: int) -> list[Photo]:
    if len(photos) <= use_all_up_to:
        return list(photos)
    months: dict[str, dict] = defaultdict(lambda: defaultdict(list))
    for p in photos:
        if p.taken:
            months[p.taken.strftime("%Y-%m")][p.taken.date()].append(p)
    chosen = []
    for month in sorted(months):
        rng = random.Random(f"{seed}:{month}")  # adding photos to one month leaves the others alone
        days = [months[month][d] for d in sorted(months[month])]
        n = min(per_month, len(days))
        # Split the month's days into equal runs and take one day from each.
        picked = [rng.choice(days[rng.randrange(i * len(days) // n, (i + 1) * len(days) // n)]) for i in range(n)]
        rest = [p for day in days for p in day if p not in picked]
        picked += rng.sample(rest, min(per_month - len(picked), len(rest)))
        chosen += sorted(picked, key=lambda p: p.taken)
    return chosen
