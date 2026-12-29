"""Pick a spread of photos: a few per month, on different days, repeatable by seed."""
from __future__ import annotations

import random
from collections import defaultdict

from .metadata import Photo


def look_back(photos: list[dict], cfg: dict, seed: int, used: set[str]) -> list[tuple[str, list[dict]]]:
    """Random photos per past place, oldest place first. `photos` are entries from scan.json."""
    groups = []
    for place in cfg["places"]:
        sources = set(place.get("from") or [place["name"]])
        pool = [p for p in photos if sources & {p["place"], p["spot"]} and p["id"] not in cfg["leaveOut"]
                and (not cfg["before"] or (p["taken"] and p["taken"][:10] < cfg["before"]))]
        random.Random(f"{seed}:{place['name']}").shuffle(pool)
        pool.sort(key=lambda p: (p["flagged"], p["id"] in used))  # good photos not shown on other cards come first
        picked = sorted(pool[:cfg["photosPerPlace"]], key=lambda p: (p["taken"] or "9999", p["id"]))
        groups.append((place["name"], picked))
    return sorted(groups, key=lambda g: (g[1][0]["taken"] if g[1] else None) or "9999")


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
