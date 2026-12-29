"""Name places offline. Nothing here touches the network, and coordinates never leave the Mac."""
from __future__ import annotations

import hashlib
from collections import Counter
from math import asin, cos, radians, sin, sqrt

from .metadata import Photo


def km(a: tuple[float, float], b: tuple[float, float]) -> float:
    la1, lo1, la2, lo2 = map(radians, (*a, *b))
    h = sin((la2 - la1) / 2) ** 2 + cos(la1) * cos(la2) * sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * asin(min(1, sqrt(h)))


def assign_places(photos: list[Photo], radius_km: float) -> dict[str, list[Photo]]:
    """Fill in photo.place. Returns unnamed clusters as {key: photos}, for naming by hand."""
    named = [p for p in photos if p.place and p.lat is not None]
    clusters: list[list[Photo]] = []
    for p in photos:
        if p.place or p.lat is None:
            continue
        here = (p.lat, p.lon)
        near = min(named, key=lambda n: km(here, (n.lat, n.lon)), default=None)
        if near and km(here, (near.lat, near.lon)) <= radius_km:
            p.place = near.place
            continue
        for c in clusters:
            if km(here, (sum(x.lat for x in c) / len(c), sum(x.lon for x in c) / len(c))) <= radius_km:
                c.append(p)
                break
        else:
            clusters.append([p])
    result = {}
    for c in sorted(clusters, key=len, reverse=True):
        # Keyed by its first photo, so the name stays valid when photos are added later.
        key = "spot-" + hashlib.sha1(c[0].id.encode()).hexdigest()[:4]
        for p in c:
            p.place = key
        result[key] = c
    return result


def top_places(photos: list[Photo], rename: dict[str, str], exclude: list[str], limit: int = 5) -> list[dict]:
    """Rank named places. Clusters still without a name are left out."""
    counts = Counter()
    for p in photos:
        if not p.place or p.place in exclude:
            continue
        name = rename.get(p.place, p.place)
        if not name.startswith("spot-") and name not in exclude:
            counts[name] += 1
    return [{"name": n, "count": c} for n, c in sorted(counts.items(), key=lambda x: (-x[1], x[0]))[:limit]]
