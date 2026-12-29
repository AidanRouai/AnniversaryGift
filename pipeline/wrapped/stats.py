from __future__ import annotations

from collections import Counter
from datetime import date, timedelta

from .metadata import Photo


def longest_streak(days) -> dict | None:
    """Longest run of consecutive calendar days. The earliest run wins a tie."""
    best, run = None, 0
    ordered = sorted(set(days))
    for i, d in enumerate(ordered):
        run = run + 1 if i and d - ordered[i - 1] == timedelta(days=1) else 1
        if best is None or run > best["days"]:
            best = {"days": run, "start": (d - timedelta(days=run - 1)).isoformat(), "end": d.isoformat()}
    return best


def month_range(first: date, last: date) -> list[str]:
    out, y, m = [], first.year, first.month
    while (y, m) <= (last.year, last.month):
        out.append(f"{y}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def compute(photos: list[Photo], places: list[dict]) -> dict:
    days = [p.taken.date() for p in photos if p.taken]
    by_month, by_day = Counter(d.strftime("%Y-%m") for d in days), Counter(days)
    months = [{"month": m, "count": by_month[m]} for m in month_range(min(days), max(days))] if days else []
    top = max(months, key=lambda m: m["count"], default=None)  # earliest wins a tie
    busiest = min(by_day.items(), key=lambda x: (-x[1], x[0]), default=None)
    return {
        "total": len(photos),
        "undated": len(photos) - len(days),
        "perMonth": months,
        "topMonth": top,
        "busiestDay": {"date": busiest[0].isoformat(), "count": busiest[1]} if busiest else None,
        "longestStreak": longest_streak(days),
        "topPlaces": places,
    }
