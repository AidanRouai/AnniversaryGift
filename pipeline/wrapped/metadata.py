"""Find photos and read their metadata: sidecar first, then Photos' own query, then EXIF."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

IMAGE_EXT = {".heic", ".heif", ".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".gif",
             ".dng", ".cr2", ".cr3", ".nef", ".arw", ".raf", ".orf", ".rw2"}
VIDEO_EXT = {".mov", ".mp4", ".m4v", ".avi", ".3gp"}


@dataclass
class Photo:
    id: str  # path relative to the export folder
    path: Path
    taken: datetime | None = None  # local wall-clock time where the photo was taken
    date_source: str = "none"
    lat: float | None = None
    lon: float | None = None
    people: list[str] = field(default_factory=list)
    place: str | None = None
    place_guessed: bool = False  # from photos taken around the same time
    town: str | None = None
    has_sidecar: bool = False
    screenshot_hint: bool = False
    # filled in by analyze.py
    sha: str = ""
    phash: int = 0
    dhash: int = 0
    width: int = 0
    height: int = 0
    sharpness: float = 0.0
    has_camera: bool = False
    thumb: str = ""
    flags: list[str] = field(default_factory=list)


def discover(root: Path) -> tuple[list[Path], list[dict]]:
    """Split an export folder into image files and a list of everything skipped, with reasons."""
    files = sorted(p for p in root.rglob("*") if p.is_file() and not p.name.startswith("."))
    images = [p for p in files if p.suffix.lower() in IMAGE_EXT]
    stems = {(p.parent, p.stem.lower()) for p in images}
    skipped = []
    for p in files:
        ext, rel = p.suffix.lower(), str(p.relative_to(root))
        if ext in VIDEO_EXT:
            live = (p.parent, p.stem.lower()) in stems
            skipped.append({"file": rel, "reason": "live-photo-video" if live else "video"})
        elif ext not in IMAGE_EXT and ext != ".json":
            skipped.append({"file": rel, "reason": "not-an-image"})
    return images, skipped


def parse_datetime(value) -> datetime | None:
    """Parse EXIF or ISO dates to local wall-clock time. The offset is dropped, not applied."""
    if not value:
        return None
    m = re.match(r"\s*(\d{4})[:-](\d\d)[:-](\d\d)[T ](\d\d):(\d\d):(\d\d)", str(value))
    if not m:
        return None
    try:
        return datetime(*map(int, m.groups()))
    except ValueError:  # e.g. 0000:00:00 00:00:00
        return None


def clean_gps(lat, lon, lat_ref="", lon_ref="") -> tuple[float | None, float | None]:
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return None, None
    if str(lat_ref).upper().startswith("S"):
        lat = -abs(lat)
    if str(lon_ref).upper().startswith("W"):
        lon = -abs(lon)
    if (abs(lat) < 1e-6 and abs(lon) < 1e-6) or not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None, None
    return lat, lon


def find_sidecar(image: Path) -> Path | None:
    for name in (image.name + ".json", image.stem + ".json"):
        if (p := image.with_name(name)).exists():
            return p
    return None


def read_sidecar(path: Path) -> dict:
    """osxphotos writes a one-item list of exiftool-style tags, e.g. EXIF:DateTimeOriginal."""
    data = json.loads(path.read_text("utf-8"))
    tags = data[0] if isinstance(data, list) and data else data
    if not isinstance(tags, dict):
        raise ValueError("unexpected sidecar format")
    lat, lon = clean_gps(tags.get("EXIF:GPSLatitude"), tags.get("EXIF:GPSLongitude"),
                         tags.get("EXIF:GPSLatitudeRef", ""), tags.get("EXIF:GPSLongitudeRef", ""))
    people = tags.get("XMP:PersonInImage") or []
    return {
        "taken": parse_datetime(tags.get("EXIF:DateTimeOriginal") or tags.get("EXIF:CreateDate")),
        "lat": lat, "lon": lon,
        "people": [people] if isinstance(people, str) else list(people),
    }


def base_name(name: str) -> str:
    """IMG_1 (2)_edited.jpeg -> img_1, undoing the suffixes osxphotos adds."""
    stem, previous = Path(name).stem, None
    while stem != previous:
        previous, stem = stem, re.sub(r"(_edited| \(\d+\))$", "", stem)
    return stem.lower()


class Library:
    """Optional output of `osxphotos query --json`: the only source of Apple's place names."""

    def __init__(self, path: Path | None):
        records = json.loads(path.read_text("utf-8")) if path and path.exists() and path.stat().st_size else []
        self.missing = sum(1 for r in records if r.get("ismissing"))
        self.count = len(records)
        self.by_name: dict[str, list[dict]] = {}
        for r in records:
            self.by_name.setdefault(base_name(r.get("original_filename") or r.get("filename") or ""), []).append(r)

    def match(self, image: Path, taken: datetime | None) -> dict | None:
        candidates = self.by_name.get(base_name(image.name), [])
        if taken:
            return next((r for r in candidates if parse_datetime(r.get("date")) == taken), None)
        return candidates[0] if len(candidates) == 1 else None


def place_from_library(record: dict) -> str | None:
    names = (record.get("place") or {}).get("names") or {}
    for key in ("city", "sub_administrative_area", "area_of_interest", "state_province", "country"):
        if values := names.get(key):
            return values[0] if isinstance(values, list) else values
    return None


def read_photo(image: Path, root: Path, exif: dict, library: Library) -> tuple[Photo, list[str]]:
    """Combine every source. `exif` comes from analyze.py. Returns the photo and any warnings."""
    photo, warnings = Photo(id=str(image.relative_to(root)), path=image), []
    if sidecar := find_sidecar(image):
        try:
            data = read_sidecar(sidecar)
            photo.has_sidecar = True
            photo.taken, photo.lat, photo.lon, photo.people = (data[k] for k in ("taken", "lat", "lon", "people"))
            photo.date_source = "sidecar" if photo.taken else "none"
        except (ValueError, OSError, KeyError) as e:
            warnings.append(f"bad sidecar, used EXIF instead ({e})")
    else:
        warnings.append("no sidecar, used EXIF instead")
    if not photo.taken and (taken := parse_datetime(exif.get("taken"))):
        photo.taken, photo.date_source = taken, "exif"
    if photo.lat is None:
        photo.lat, photo.lon = clean_gps(exif.get("lat"), exif.get("lon"))
    if record := library.match(image, photo.taken):
        if not photo.taken and (taken := parse_datetime(record.get("date"))):
            photo.taken, photo.date_source = taken, "library"
        if photo.lat is None:
            photo.lat, photo.lon = clean_gps(record.get("latitude"), record.get("longitude"))
        photo.people = photo.people or [p for p in record.get("persons") or [] if p != "_UNKNOWN_"]
        photo.place = place_from_library(record)
        photo.screenshot_hint = bool(record.get("screenshot"))
    if not photo.taken:
        warnings.append("no date found: counted in the total, left out of monthly stats")
    return photo, warnings
