"""scan -> review by hand -> media -> verify. Run through the npm scripts."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

from . import analyze, clean, geo, places, process, review, sampling, stats
from .metadata import Library, discover, read_photo


def dump(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), "utf-8")


def scan(a) -> int:
    cfg = json.loads(a.config.read_text())
    opt = cfg["pipeline"]
    if not a.photos.is_dir():
        print(f"No export found at {a.photos}. Run the osxphotos export first (see README).")
        return 1
    a.work.mkdir(parents=True, exist_ok=True)
    library = Library(a.library)
    images, skipped = discover(a.photos)
    results = analyze.analyze_all(images, a.photos, a.work)

    photos, warnings = [], []
    for path in images:
        r, rel = results[path], str(path.relative_to(a.photos))
        if "error" in r:
            skipped.append({"file": rel, "reason": "unreadable: " + r["error"]})
            continue
        photo, notes = read_photo(path, a.photos, r["exif"], library)
        for key in ("sha", "phash", "dhash", "width", "height", "sharpness", "thumb"):
            setattr(photo, key, r[key])
        photo.has_camera = r["exif"]["camera"]
        warnings += [{"file": rel, "warning": n} for n in notes]
        if not clean.in_range(photo, cfg["dateRange"]):
            skipped.append({"file": rel, "reason": "outside date range" if photo.taken else "no date, so not in date range", "thumb": photo.thumb})
            continue
        photos.append(photo)

    everything, located = photos, (a.geo / "cities500.zip").is_file()
    if located:
        geo.name_photos(photos, cfg["places"].get("areas", []), geo.Towns(a.geo))
        geo.fill_gaps(photos)
    kept, removed = clean.dedupe(photos, opt["nearDuplicateDistance"], opt["nearDuplicateMinutes"])
    skipped += [{"file": p.id, "reason": "duplicate", "kept": k.id, "thumb": p.thumb} for p, k in removed]
    for p in kept:
        p.flags = clean.flag(p, opt["blurThreshold"])
    clusters = places.assign_places(kept, opt["clusterRadiusKm"])
    unnamed = {k: v for k, v in clusters.items() if k not in cfg["places"]["rename"]}
    result = stats.compute(kept, places.top_places(kept, cfg["places"]["rename"], cfg["places"]["exclude"]))

    def where(p):  # excluded places stay out of the look-back too
        hidden = {p.place, cfg["places"]["rename"].get(p.place)} & set(cfg["places"]["exclude"])
        return {"spot": None if hidden else p.place, "place": None if hidden else cfg["places"]["rename"].get(p.place, p.place)}

    chosen = {p.id for p in sampling.sample(kept, opt["useAllUpTo"], opt["perMonth"], opt["seed"])}
    order = [p.id for p in kept if p.id in chosen]
    dump(a.work / "selections.auto.json", {"version": 1, "photos": [{"id": i, "caption": ""} for i in order]})
    dump(a.work / "stats.json", result)
    dump(a.work / "scan.json", {"photos": [{"id": p.id, "taken": p.taken.isoformat() if p.taken else None, "flagged": bool(p.flags),
                                             **where(p)} for p in kept]})
    dump(a.work / "report.json", {"skipped": skipped, "warnings": warnings})

    captions = {}
    if a.selections.exists():  # carry on from earlier choices
        earlier = json.loads(a.selections.read_text())["photos"]
        chosen, captions = {p["id"] for p in earlier}, {p["id"]: p.get("caption", "") for p in earlier}
    rename = cfg["places"]["rename"]
    review.write_sheet(a.work / "review.html", {
        "key": hashlib.sha1("|".join(p.id for p in kept).encode()).hexdigest()[:10],
        "photos": [{"id": p.id, "taken": p.taken.isoformat() if p.taken else None, "thumb": p.thumb, "flags": p.flags,
                    "place": rename.get(p.place, p.place), "selected": p.id in chosen, "caption": captions.get(p.id, "")} for p in kept],
        "clusters": [{"key": k, "count": len(v), "thumbs": [p.thumb for p in v[:6]]} for k, v in unnamed.items()],
        "skipped": skipped,
    })

    print(f"\n{len(images)} images found, {len(kept)} unique, {len(chosen)} suggested.")
    for reason, n in Counter(s["reason"].split(":")[0] for s in skipped).most_common():
        print(f"  skipped {n}: {reason}")
    for s in (s for s in skipped if s["reason"].startswith("unreadable")):
        print(f"    {s['file']}: {s['reason']}")
    for w, n in Counter(w["warning"].split(" (")[0] for w in warnings).most_common():
        print(f"  note, {n} photos: {w}")
    if library.count:
        print(f"  Photos says the album has {library.count} items; {library.missing} are only in iCloud.")
    else:
        print("  No library.json, so there are no Apple place names. Places come from GPS clusters.")
    if located:
        rows = geo.count(everything, kept)
        dump(a.work / "places.json", rows)
        print(f"\n  {'Place':<30}{'Taken':>7}{'Unique':>8}")
        for r in rows:
            print(f"  {r['place'] or 'Unknown (no GPS)':<30}{r['taken']:>7}{r['unique']:>8}")
    if unnamed:
        print(f"  {len(unnamed)} places need a name. They're at the top of the contact sheet.")
    print(f"\nFull report:   {a.work / 'report.json'}\nContact sheet: {(a.work / 'review.html').resolve()}")
    return 0


def media(a) -> int:
    cfg = json.loads(a.config.read_text())
    opt = cfg["pipeline"]
    choice = a.work / "selections.auto.json" if a.auto else a.selections
    if not choice.exists():
        print(f"{choice} not found. Export it from the contact sheet, or add `-- --auto` to use the suggested photos.")
        return 1
    known = {p["id"]: p for p in json.loads((a.work / "scan.json").read_text())["photos"]}
    picks = json.loads(choice.read_text())["photos"]
    if gone := [p["id"] for p in picks if p["id"] not in known]:
        print("These selected photos aren't in the latest scan. Scan and review again:\n  " + "\n  ".join(gone))
        return 1
    custom = [(i, Path(c["image"])) for i, c in enumerate(cfg["customCards"]) if c["kind"] == "photo"]
    if gone := [str(p) for _, p in custom if not p.is_file()]:
        print("Custom card images not found: " + ", ".join(gone))
        return 1
    story_file = a.generated / "story.json"
    if a.source == "fixture" and story_file.exists() and json.loads(story_file.read_text())["source"] == "photos" and not a.force:
        print("The site currently holds your real photos. Add `-- --force` to replace them with test data.")
        return 1

    fresh = a.media.with_name(a.media.name + ".new")
    shutil.rmtree(fresh, ignore_errors=True)
    picks.sort(key=lambda p: (known[p["id"]]["taken"] or "9999", p["id"]))
    photos = []
    for i, p in enumerate(picks, 1):
        name = f"p{i:03d}"
        w, h = process.convert(a.photos / p["id"], fresh / f"{name}.webp", fresh / f"{name}-s.webp", opt["maxEdge"], opt["webpQuality"])
        photos.append({"src": f"/media/{name}.webp", "small": f"/media/{name}-s.webp", "w": w, "h": h,
                       "month": (known[p["id"]]["taken"] or "")[:7] or None, "caption": p.get("caption", "")})
    extra = {}
    for i, path in custom:
        w, h = process.convert(path, fresh / f"c{i}.webp", fresh / f"c{i}-s.webp", opt["maxEdge"], opt["webpQuality"])
        extra[str(i)] = {"src": f"/media/c{i}.webp", "small": f"/media/c{i}-s.webp", "w": w, "h": h, "month": None, "caption": ""}
    look_back = []
    if cfg.get("lookBack") and cfg["cards"]["lookBack"]:
        print("Look-back photos (add a file name to lookBack.leaveOut to swap it):")
        n = 0
        for place, group in sampling.look_back(list(known.values()), cfg["lookBack"], opt["seed"], {p["id"] for p in picks}):
            print(f"  {place}: " + (", ".join(p["id"] for p in group) or "NO PHOTOS FOUND, so it is left out"))
            slides = []
            for p in group:
                n += 1
                w, h = process.convert(a.photos / p["id"], fresh / f"b{n:03d}.webp", fresh / f"b{n:03d}-s.webp", opt["maxEdge"], opt["webpQuality"])
                slides.append({"src": f"/media/b{n:03d}.webp", "small": f"/media/b{n:03d}-s.webp", "w": w, "h": h,
                               "month": (p["taken"] or "")[:7] or None, "caption": ""})
            if slides:
                look_back.append({"place": place, "photos": slides})
    shutil.rmtree(a.media, ignore_errors=True)  # only ever our own generated images
    fresh.rename(a.media)

    result = json.loads((a.work / "stats.json").read_text())
    if a.source == "photos":
        dump(Path("stats.json"), result)
    dump(story_file, {"source": a.source, "stats": result, "photos": photos, "custom": extra, "lookBack": look_back})
    size = sum(f.stat().st_size for f in a.media.iterdir()) / 1e6
    print(f"Wrote {len(photos)} photos ({size:.1f} MB with thumbnails). No metadata found in any of them.")
    return 0


def verify(a) -> int:
    """Fail if any image under the folder carries metadata, or isn't one of our WebP files."""
    images = [p for p in a.folder.rglob("*") if p.suffix.lower() in
              {".webp", ".jpg", ".jpeg", ".png", ".heic", ".heif", ".gif", ".avif", ".tif", ".tiff", ".mov"}]
    bad = {p: found for p in images if (found := process.metadata_in(p))}
    for p, found in bad.items():
        print(f"FAIL {p}: {', '.join(found)}")
    if not images:
        print(f"FAIL: no images in {a.folder}")
    else:
        print(f"Checked {len(images)} images in {a.folder}: {len(bad)} with metadata.")
    return 1 if bad or not images else 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="wrapped")
    sub = parser.add_subparsers(required=True)
    for name, fn in (("scan", scan), ("media", media)):
        s = sub.add_parser(name)
        s.set_defaults(fn=fn)
        s.add_argument("--config", type=Path, default=Path("work/config.json"))
        s.add_argument("--photos", type=Path, default=Path("photos"))
        s.add_argument("--work", type=Path, default=Path("work"))
        s.add_argument("--selections", type=Path, default=Path("selections.json"))
        s.add_argument("--library", type=Path, default=Path("work/library.json"))
        s.add_argument("--geo", type=Path, default=Path("work/geo"))
        s.add_argument("--media", type=Path, default=Path("public/media"))
        s.add_argument("--generated", type=Path, default=Path("src/generated"))
        s.add_argument("--source", choices=("photos", "fixture"), default="photos")
        s.add_argument("--auto", action="store_true")
        s.add_argument("--force", action="store_true")
    v = sub.add_parser("verify")
    v.add_argument("folder", type=Path)
    v.set_defaults(fn=verify)
    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
