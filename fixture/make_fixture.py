"""Build a fake osxphotos export with the awkward cases a real one has. All images are drawn here."""
from __future__ import annotations

import json
import random
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pillow_heif
from PIL import Image, ImageDraw, ImageFilter

pillow_heif.register_heif_opener()
PALETTES = [("#F7B267", "#F25C54", "#2D3047"), ("#A8DADC", "#457B9D", "#E63946"), ("#CDEAC0", "#2A9D8F", "#264653"),
            ("#FFC8DD", "#9D4EDD", "#3C096C"), ("#FFE066", "#247BA0", "#F25F5C"), ("#D8E2DC", "#6D6875", "#B5838D")]
# city, lat, lon, is a name known to Apple Photos
SPOTS = [("Portland", 45.5231, -122.6765, True), ("Cannon Beach", 45.8918, -123.9615, True), ("Seattle", 47.6062, -122.3321, True),
         ("Hood River", 45.7054, -121.5215, True), ("Bend", 44.0582, -121.3153, True), (None, -33.8568, 151.2153, False)]


def scene(seed: int, size=(1200, 900)) -> Image.Image:
    """A made-up landscape with two little figures. Different seeds look clearly different."""
    r = random.Random(seed)
    sky, land, accent = r.choice(PALETTES)
    w, h = size
    im = Image.new("RGB", size, sky)
    d = ImageDraw.Draw(im)
    sx, sy, sr = r.randrange(w), r.randrange(int(h * .5)), r.randrange(60, 220)
    d.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=accent)
    for i in range(3):
        base = h * (.45 + .17 * i) + r.randrange(-60, 60)
        pts = [(x, base + r.randrange(-130, 130)) for x in range(0, w + 200, r.choice((150, 200, 300)))]
        tone = Image.blend(Image.new("RGB", (1, 1), land), Image.new("RGB", (1, 1), "#101820"), i * .25).getpixel((0, 0))
        d.polygon([(0, h), *pts, (w, h)], fill=tone)
    cx, base = r.randrange(int(w * .25), int(w * .7)), int(h * .93)
    for j, colour in enumerate((accent, "#FFF6E9")):
        x, tall = cx + j * int(w * .1), int(h * (.3 - .03 * j))
        d.rounded_rectangle((x - w * .04, base - tall * .7, x + w * .04, base), 40, fill=colour)
        d.ellipse((x - w * .033, base - tall, x + w * .033, base - tall + w * .066), fill="#C68B59")
    noise = np.random.default_rng(seed).normal(0, 9, (h, w, 1))
    return Image.fromarray(np.clip(np.asarray(im, dtype=np.float32) + noise, 0, 255).astype("uint8"))


def dms(v):
    v = abs(v)
    return (int(v), int(v * 60 % 60), round(v * 3600 % 60, 2))


def exif_for(taken, gps, orientation=1):
    e = Image.Exif()
    e[271], e[272], e[274] = "Apple", "iPhone 17", orientation
    if taken:
        e.get_ifd(0x8769)[36867] = taken.strftime("%Y:%m:%d %H:%M:%S")
    if gps:
        e.get_ifd(0x8825).update({1: "N" if gps[0] >= 0 else "S", 2: dms(gps[0]), 3: "E" if gps[1] >= 0 else "W", 4: dms(gps[1])})
    return e


def sidecar(path: Path, taken, gps, people=("Robin", "Sam")):
    tags = {"SourceFile": path.name, "ExifTool:ExifToolVersion": "12.00", "File:FileName": path.name, "XMP:PersonInImage": list(people)}
    if gps:
        tags |= {"EXIF:GPSLatitude": gps[0], "EXIF:GPSLongitude": gps[1],
                 "EXIF:GPSLatitudeRef": "N" if gps[0] >= 0 else "S", "EXIF:GPSLongitudeRef": "E" if gps[1] >= 0 else "W"}
    if taken:
        t = taken.strftime("%Y:%m:%d %H:%M:%S")
        tags |= {"EXIF:DateTimeOriginal": t, "EXIF:CreateDate": t, "EXIF:OffsetTimeOriginal": "-07:00"}
    path.with_name(path.name + ".json").write_text(json.dumps([tags]))


def build(out: Path) -> None:
    photos = out / "photos"
    shutil.rmtree(photos, ignore_errors=True)
    photos.mkdir(parents=True)
    r, n, library = random.Random(7), 0, []
    pool = ThreadPoolExecutor(4)
    jobs = []

    def write(path, im, seed, size, options):
        (im or scene(seed, size)).save(path, quality=88, **options)

    def add(taken, spot=0, *, im=None, ext="HEIC", side=True, gps=True, exif=True, name=None, orientation=1, live=False, known=True):
        nonlocal n
        n += 1
        city, lat, lon, named = SPOTS[spot]
        where = (lat + r.uniform(-.01, .01), lon + r.uniform(-.01, .01)) if gps is True else gps
        path = photos / (name or f"IMG_{n:04d}.{ext}")
        jobs.append(pool.submit(write, path, im, n, (1200, 900) if n % 3 else (900, 1200),
                                {"exif": exif_for(taken, where, orientation)} if exif else {}))
        if side:
            sidecar(path, taken, where)
        if live:
            path.with_suffix(".mov").write_bytes(b"\0\0\0\x14ftypqt  fake")
            sidecar(path.with_suffix(".mov"), taken, where)
        if known and taken:
            library.append({"original_filename": path.name.replace("_edited", ""), "date": taken.isoformat() + "-07:00",
                            "latitude": where[0] if where else None, "longitude": where[1] if where else None, "persons": ["Robin", "Sam"],
                            "place": {"name": city, "names": {"city": [city]}} if named and where else {}, "screenshot": False, "ismissing": False})
        return path

    # April and August stay empty. June is the top month.
    for month, count in {1: 5, 2: 4, 3: 6, 5: 7, 6: 14, 7: 8, 9: 5, 10: 7, 11: 1, 12: 6}.items():
        for i in range(count):
            day = 1 + (i * 27 // count)
            spot = r.choices(range(6), (10, 6, 5, 4, 3, 3))[0]
            add(datetime(2026, month, day, 9 + i % 11, r.randrange(60), 5), spot, live=i % 4 == 0, ext="HEIC" if i % 2 else "jpeg")
    for i in range(6):  # a six-day trip
        add(datetime(2026, 6, 10, 23, 50) + timedelta(days=i), 1)

    t = datetime(2026, 7, 21, 18, 0)
    burst = scene(500)
    add(t, 2, im=burst, name="burst_a.HEIC")
    add(t + timedelta(seconds=2), 2, im=burst.crop((6, 4, 1196, 896)).resize((1200, 900)), name="burst_b.HEIC")
    add(t + timedelta(seconds=4), 2, im=Image.blend(burst, Image.new("RGB", burst.size, "white"), .06), name="burst_c.HEIC")
    jobs[-3].result()
    shutil.copy(photos / "burst_a.HEIC", photos / "burst_a (1).HEIC")
    add(datetime(2026, 5, 9, 12), 0, side=False, name="no_sidecar.HEIC", known=False)
    add(datetime(2026, 5, 11, 12), 0, gps=None, name="no_gps.jpeg")
    add(datetime(2026, 5, 13, 12), 0, gps=(0.0, 0.0), name="zero_gps.HEIC")
    add(None, 0, side=False, gps=None, exif=False, name="no_date.jpg", known=False)
    add(datetime(2026, 9, 14, 12), 3, im=scene(600).rotate(90, expand=True), orientation=6, name="rotated.jpg")
    add(datetime(2026, 9, 16, 12), 3, name="fixed_edited.jpeg")
    add(datetime(2026, 10, 20, 12), 4, im=scene(700).filter(ImageFilter.GaussianBlur(14)), name="soft.jpg")
    shot = Image.new("RGB", (900, 1948), "#f4f4f6")
    d = ImageDraw.Draw(shot)
    for y in range(150, 1800, 130):
        d.rounded_rectangle((40 if y % 260 else 300, y, 600 if y % 260 else 860, y + 90), 40, fill="#4a7dff" if y % 260 else "#d9d9de")
    add(datetime(2026, 10, 22, 12), im=shot, name="chat.PNG", gps=None, exif=False)
    broken = photos / "broken.HEIC"
    broken.write_bytes(b"this is not an image")
    sidecar(broken, datetime(2026, 3, 3, 3), None)
    (photos / "bad_sidecar.jpg.json").write_text("{not json")
    scene(800).save(photos / "bad_sidecar.jpg", exif=exif_for(datetime(2026, 2, 20, 10), None))
    (photos / "holiday.mp4").write_bytes(b"fake video")
    (photos / "notes.aae").write_text("x")
    for job in jobs:
        job.result()
    pool.shutdown()
    (out / "library.json").write_text(json.dumps(library))
    print(f"Fixture: {len(list(photos.iterdir()))} files in {photos}")


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else "fixture/out"))
