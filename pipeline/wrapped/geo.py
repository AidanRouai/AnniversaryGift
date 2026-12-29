"""Name places from GPS using a downloaded town list. Lookups happen on this Mac; no coordinates are sent anywhere."""
from __future__ import annotations

import io
import zipfile
from bisect import bisect
from collections import Counter
from datetime import timedelta
from pathlib import Path

import numpy as np

from .metadata import Photo


class Towns:
    """GeoNames cities500 (CC BY 4.0)."""

    def __init__(self, folder: Path):
        def table(name):
            return [line.split("\t") for line in (folder / name).read_text("utf-8").splitlines() if not line.startswith("#")]
        self.states = {r[0]: r[1] for r in table("admin1CodesASCII.txt")}
        self.countries = {r[0]: r[4] for r in table("countryInfo.txt")}
        with zipfile.ZipFile(folder / "cities500.zip").open("cities500.txt") as f:
            rows = [line.split("\t") for line in io.TextIOWrapper(f, "utf-8")]
        self.names = [r[1] for r in rows]
        self.codes = [(r[8], r[10]) for r in rows]
        self.lat = np.radians(np.array([float(r[4]) for r in rows]))
        self.lon = np.radians(np.array([float(r[5]) for r in rows]))
        self.people = np.array([int(r[14] or 0) for r in rows])

    def look_up(self, lat: float, lon: float) -> tuple[str, str, str]:
        """(country code, state code, best-known town nearby)"""
        a, b = np.radians(lat), np.radians(lon)
        h = np.sin((self.lat - a) / 2) ** 2 + np.cos(a) * np.cos(self.lat) * np.sin((self.lon - b) / 2) ** 2
        km = 12742 * np.arcsin(np.sqrt(np.minimum(h, 1)))
        nearest = int(km.argmin())
        near = np.flatnonzero(km <= 15)
        town = self.names[near[self.people[near].argmax()]] if len(near) else f"near {self.names[nearest]}"
        return *self.codes[nearest], town

    def region(self, country: str, state: str) -> str:
        return self.states.get(f"{country}.{state}", country) if country == "US" else self.countries.get(country, country)


def name_photos(photos: list[Photo], areas: list[dict], towns: Towns) -> None:
    """The first matching area wins. Anywhere else is named by US state, or by country."""
    by_file = {f: a["name"] for a in areas for f in a.get("photos", [])}
    for p in photos:
        if p.lat is not None:
            country, state, p.town = towns.look_up(p.lat, p.lon)
            if not p.place:
                p.place = next((a["name"] for a in areas if _inside(p, a.get("box")) or a.get("region") in (country, f"{country}.{state}")),
                               towns.region(country, state))
        if p.id in by_file:
            p.place = by_file[p.id]


def _inside(p: Photo, box) -> bool:
    return bool(box) and box[0] <= p.lat <= box[2] and box[1] <= p.lon <= box[3]  # south, west, north, east


def fill_gaps(photos: list[Photo], hours: float = 4) -> int:
    """A photo without GPS gets the place of the photos taken just before and after, if those agree."""
    known = sorted((p for p in photos if p.place and p.taken), key=lambda p: p.taken)
    times, filled = [p.taken for p in known], []
    for p in photos:
        if p.place or not p.taken:
            continue
        i = bisect(times, p.taken)
        near = {q.place for q in known[max(0, i - 1):i + 1] if abs(q.taken - p.taken) <= timedelta(hours=hours)}
        if len(near) == 1:
            filled.append((p, near.pop()))
    for p, place in filled:
        p.place, p.place_guessed = place, True
    return len(filled)


def count(photos: list[Photo], kept: list[Photo]) -> list[dict]:
    """Per place: every picture taken, how many are left after removing duplicates, and the towns."""
    taken, unique = Counter(p.place for p in photos), Counter(p.place for p in kept)
    rows = []
    for place, n in taken.most_common():
        here = [p for p in photos if p.place == place]
        rows.append({"place": place, "taken": n, "unique": unique[place], "guessed": sum(p.place_guessed for p in here),
                     "years": sorted({p.taken.year for p in here if p.taken}),
                     "towns": dict(Counter(p.town for p in here if p.town).most_common())})
    return rows
