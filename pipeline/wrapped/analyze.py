"""Decode each image once: hashes, sharpness, EXIF and a review thumbnail. Runs in parallel."""
from __future__ import annotations

import hashlib
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import imagehash
import numpy as np
import pillow_heif
from PIL import Image, ImageOps

pillow_heif.register_heif_opener()


def _degrees(values, ref) -> float | None:
    try:
        d, m, s = (float(v) for v in values)
    except (TypeError, ValueError, ZeroDivisionError):
        return None
    value = d + m / 60 + s / 3600
    return -value if str(ref).upper().startswith(("S", "W")) else value


def read_exif(im: Image.Image) -> dict:
    exif = im.getexif()
    sub, gps = exif.get_ifd(0x8769), exif.get_ifd(0x8825)
    return {
        "taken": sub.get(36867) or sub.get(36868) or exif.get(306),
        "lat": _degrees(gps.get(2), gps.get(1)), "lon": _degrees(gps.get(4), gps.get(3)),
        "camera": bool(exif.get(271) or exif.get(272)),
    }


def sharpness(im: Image.Image) -> float:
    """Variance of the Laplacian on a small grayscale copy. Low means soft or blurry."""
    g = im.convert("L")
    g.thumbnail((512, 512))
    a = np.asarray(g, dtype=np.float32)
    if min(a.shape) < 3:
        return 0.0
    return float((4 * a[1:-1, 1:-1] - a[:-2, 1:-1] - a[2:, 1:-1] - a[1:-1, :-2] - a[1:-1, 2:]).var())


def analyze(job: tuple[str, str]) -> dict:
    path, thumb = Path(job[0]), Path(job[1])
    try:
        with Image.open(path) as source:
            exif = read_exif(source)
            im = ImageOps.exif_transpose(source).convert("RGB")
        width, height = im.size
        im.thumbnail((640, 640))
        thumb.parent.mkdir(parents=True, exist_ok=True)
        im.save(thumb, "JPEG", quality=78)
        return {
            "sha": hashlib.sha256(path.read_bytes()).hexdigest(),
            "phash": int(str(imagehash.phash(im)), 16), "dhash": int(str(imagehash.dhash(im)), 16),
            "width": width, "height": height, "sharpness": round(sharpness(im), 1), "exif": exif,
        }
    except Exception as e:  # any decoder failure is reported, never hidden
        return {"error": f"{type(e).__name__}: {e}"}


def analyze_all(images: list[Path], root: Path, work: Path) -> dict[Path, dict]:
    """Analyze every image, reusing cached results for files that have not changed."""
    cache_file = work / "cache.json"
    cache = json.loads(cache_file.read_text()) if cache_file.exists() else {}
    results, jobs = {}, []
    for p in images:
        st = p.stat()
        key = f"{p.relative_to(root)}|{st.st_size}|{st.st_mtime_ns}"
        thumb = work / "thumbs" / (hashlib.sha1(key.encode()).hexdigest()[:16] + ".jpg")
        if key in cache and thumb.exists():
            results[p] = cache[key]
        else:
            jobs.append((p, key, thumb))
    if jobs:
        # Leave cores free so the Mac stays responsive.
        with ProcessPoolExecutor(max(1, min(6, (os.cpu_count() or 4) - 2))) as pool:
            for (p, key, thumb), r in zip(jobs, pool.map(analyze, [(str(p), str(t)) for p, _, t in jobs], chunksize=4)):
                r["thumb"] = thumb.name
                results[p] = r
                if "error" not in r:
                    cache[key] = r
        cache_file.write_text(json.dumps(cache))
    return results
