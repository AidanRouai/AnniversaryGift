"""Date filtering, flags and duplicate removal."""
from __future__ import annotations

from datetime import date, datetime

from .metadata import Photo


def in_range(photo: Photo, date_range) -> bool:
    if date_range == "all":
        return True
    if not photo.taken:
        return False
    return date.fromisoformat(date_range["from"]) <= photo.taken.date() <= date.fromisoformat(date_range["to"])


def flag(photo: Photo, blur_threshold: float) -> list[str]:
    flags = []
    long, short = max(photo.width, photo.height), max(1, min(photo.width, photo.height))
    phone_png = photo.path.suffix.lower() == ".png" and not photo.has_camera and long / short > 1.7
    if photo.screenshot_hint or "screenshot" in photo.path.name.lower() or phone_png:
        flags.append("screenshot")
    if photo.sharpness < blur_threshold:
        flags.append("blurry")
    if not photo.taken:
        flags.append("no date")
    return flags


def _distance(a: int, b: int) -> int:
    return (a ^ b).bit_count()


def is_duplicate(a: Photo, b: Photo, distance: int, minutes: float) -> bool:
    if a.sha == b.sha:
        return True
    p, d = _distance(a.phash, b.phash), _distance(a.dhash, b.dhash)
    if p <= 2 and d <= 2:  # the same picture re-saved, whenever that was
        return True
    if not (a.taken and b.taken) or abs((a.taken - b.taken).total_seconds()) > minutes * 60:
        return False
    return p <= distance and d <= distance * 1.5


def dedupe(photos: list[Photo], distance: int, minutes: float) -> tuple[list[Photo], list[tuple[Photo, Photo]]]:
    """Keep the best of each group. Returns (kept, [(removed, kept_instead)])."""
    best_first = sorted(photos, key=lambda p: (-p.width * p.height, not p.has_sidecar, p.taken is None, -p.sharpness, p.id))
    kept, removed = [], []
    for photo in best_first:
        match = next((k for k in kept if is_duplicate(photo, k, distance, minutes)), None)
        if not match:
            kept.append(photo)
            continue
        removed.append((photo, match))
        # Don't lose details that only the discarded copy had.
        match.place = match.place or photo.place
        match.people = match.people or photo.people
        if match.lat is None:
            match.lat, match.lon = photo.lat, photo.lon
        if not match.taken:
            match.taken, match.date_source = photo.taken, photo.date_source
    kept.sort(key=lambda p: (p.taken or datetime.max, p.id))
    return kept, removed
