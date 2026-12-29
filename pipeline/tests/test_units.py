import json
import random
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from make_fixture import exif_for, scene
from PIL import Image, ImageCms
from wrapped import analyze, clean, geo, places, process, sampling, stats
from wrapped.metadata import (Library, Photo, base_name, clean_gps, discover, parse_datetime,
                              read_photo, read_sidecar)

NO_EXIF = {"taken": None, "lat": None, "lon": None}


def photo(i=0, taken=None, **kw):
    r = random.Random(i)
    base = dict(id=f"{i}.jpg", path=Path(f"{i}.jpg"), taken=taken, sha=str(i), phash=r.getrandbits(64), dhash=r.getrandbits(64), width=100, height=100)
    return Photo(**(base | kw))


# --- metadata and dates ---
def test_dates_keep_local_time():
    late = datetime(2026, 6, 30, 23, 59, 1)
    assert parse_datetime("2026:06:30 23:59:01") == late
    assert parse_datetime("2026-06-30T23:59:01.123456-07:00") == late  # not moved to July by UTC


@pytest.mark.parametrize("bad", [None, "", "0000:00:00 00:00:00", "nonsense", "2026:13:40 10:00:00"])
def test_bad_dates(bad):
    assert parse_datetime(bad) is None


def test_gps():
    assert clean_gps(0, 0) == (None, None)
    assert clean_gps(0.0, 12.5) == (0.0, 12.5)  # on the equator is a real place
    assert clean_gps(33.8, 151.2, "S", "E") == (-33.8, 151.2)
    assert clean_gps(-33.8, -70.1, "S", "W") == (-33.8, -70.1)
    assert clean_gps(None, 3) == (None, None)
    assert clean_gps(200, 3) == (None, None)


def test_sidecar(tmp_path):
    f = tmp_path / "a.HEIC.json"
    f.write_text(json.dumps([{"EXIF:DateTimeOriginal": "2026:01:02 03:04:05", "EXIF:OffsetTimeOriginal": "+09:00", "EXIF:GPSLatitude": 45.5,
                              "EXIF:GPSLongitude": -122.6, "EXIF:GPSLongitudeRef": "W", "XMP:PersonInImage": ["Robin"]}]))
    assert read_sidecar(f) == {"taken": datetime(2026, 1, 2, 3, 4, 5), "lat": 45.5, "lon": -122.6, "people": ["Robin"]}


def test_exif_fallback_when_sidecar_missing_or_broken(tmp_path):
    exif = {"taken": "2026:02:20 10:00:00", "lat": 1.0, "lon": 2.0}
    (tmp_path / "b.jpg.json").write_text("{oops")
    for name in ("a.jpg", "b.jpg"):
        p, warnings = read_photo(tmp_path / name, tmp_path, exif, Library(None))
        assert (p.taken, p.date_source, p.lat, len(warnings)) == (datetime(2026, 2, 20, 10), "exif", 1.0, 1)


@pytest.mark.parametrize("ext", ["heic", "jpg"])
def test_exif_from_real_files(tmp_path, ext):
    f = tmp_path / f"x.{ext}"
    scene(1, (300, 200)).save(f, exif=exif_for(datetime(2026, 5, 4, 3, 2, 1), (-33.8568, 151.2153)))
    r = analyze.analyze((str(f), str(tmp_path / "t.jpg")))["exif"]
    assert parse_datetime(r["taken"]) == datetime(2026, 5, 4, 3, 2, 1)
    assert r["lat"] == pytest.approx(-33.8568, abs=1e-3) and r["lon"] == pytest.approx(151.2153, abs=1e-3)


def test_library_place_names(tmp_path):
    f = tmp_path / "l.json"
    f.write_text(json.dumps([{"original_filename": "IMG_1.HEIC", "date": f"2026-0{m}-01T10:00:00-07:00", "place": {"names": {"city": [c]}}}
                             for m, c in ((1, "Bend"), (2, "Seattle"))]))
    p, _ = read_photo(tmp_path / "IMG_1 (1)_edited.jpeg", tmp_path, NO_EXIF | {"taken": "2026:02:01 10:00:00"}, Library(f))
    assert p.place == "Seattle"
    assert base_name("IMG_1_edited (2).jpeg") == "img_1"


def test_discover_explains_every_skip(tmp_path):
    for n in ("a.HEIC", "a.mov", "b.mp4", "c.aae", "a.HEIC.json"):
        (tmp_path / n).touch()
    images, skipped = discover(tmp_path)
    assert [p.name for p in images] == ["a.HEIC"]
    assert {s["file"]: s["reason"] for s in skipped} == {"a.mov": "live-photo-video", "b.mp4": "video", "c.aae": "not-an-image"}


def test_date_range_is_inclusive_and_local():
    r = {"from": "2026-01-01", "to": "2026-01-31"}
    assert clean.in_range(photo(taken=datetime(2026, 1, 31, 23, 59)), r)
    assert not clean.in_range(photo(taken=datetime(2026, 2, 1)), r)
    assert not clean.in_range(photo(), r) and clean.in_range(photo(), "all")


# --- dedupe ---
def test_dedupe_near_identical_needs_closeness_in_time():
    t = datetime(2026, 1, 1)
    a = photo(1, t, phash=0, dhash=0, width=200, id="big")
    b = photo(2, t + timedelta(minutes=1), phash=0b1111, dhash=0b1111, lat=1.0, lon=2.0)
    c = photo(3, t + timedelta(days=9), phash=0b1111, dhash=0b1111 << 8)
    kept, removed = clean.dedupe([b, c, a], 8, 10)
    assert [k.id for k in kept] == ["big", "3.jpg"]
    assert [(r.id, k.id) for r, k in removed] == [("2.jpg", "big")]
    assert kept[0].lat == 1.0  # detail rescued from the copy


def test_dedupe_exact_copies_with_different_dates():
    kept, _ = clean.dedupe([photo(1, datetime(2026, 1, 1), sha="x"), photo(2, datetime(2026, 5, 1), sha="x")], 8, 10)
    assert len(kept) == 1


# --- selection ---
def year(per_day=2):
    out, i = [], 0
    for m in (1, 2, 3, 6):
        for d in range(1, 29, 3):
            for _ in range(per_day):
                i += 1
                out.append(photo(i, datetime(2026, m, d, 12)))
    return out + [photo(999, datetime(2026, 9, 5))]


def test_selection_small_album_uses_everything():
    ps = year()[:40]
    assert sampling.sample(ps, 40, 3, 1) == ps
    assert len(sampling.sample(year()[:41], 40, 3, 1)) < 41


def test_selection_spread_and_repeatable():
    ps = year()
    a = sampling.sample(ps, 40, 3, 1)
    assert a == sampling.sample(ps, 40, 3, 1) != sampling.sample(ps, 40, 3, 2)
    for m in (1, 2, 3, 6):
        days = [p.taken.day for p in a if p.taken.month == m]
        assert len(set(days)) == 3 and max(days) - min(days) >= 6
    assert sum(p.taken.month == 9 for p in a) == 1  # a month with one photo still counts


def test_selection_one_busy_day_still_fills_the_month():
    ps = [photo(i, datetime(2026, 1, 1, 8, i)) for i in range(50)]
    a = sampling.sample(ps, 40, 3, 1)
    assert len({p.id for p in a}) == 3


# --- stats and places ---
def test_streaks():
    d = date(2026, 2, 27)
    run = [d + timedelta(days=i) for i in range(4)]
    assert stats.longest_streak(run + run + [date(2026, 1, 1)]) == {"days": 4, "start": "2026-02-27", "end": "2026-03-02"}
    assert stats.longest_streak([date(2025, 12, 31), date(2026, 1, 1)])["days"] == 2
    assert stats.longest_streak([d])["days"] == 1
    assert stats.longest_streak([]) is None


def test_stats_with_empty_months_and_undated():
    ps = [photo(1, datetime(2025, 12, 5)), photo(2, datetime(2026, 2, 1)), photo(3, datetime(2026, 2, 1)), photo(4)]
    s = stats.compute(ps, [])
    assert s["total"] == 4 and s["undated"] == 1
    assert s["perMonth"] == [{"month": "2025-12", "count": 1}, {"month": "2026-01", "count": 0}, {"month": "2026-02", "count": 2}]
    assert s["topMonth"]["month"] == "2026-02" and s["busiestDay"] == {"date": "2026-02-01", "count": 2}
    assert stats.compute([], [])["topMonth"] is None


def test_places():
    ps = [photo(1, lat=45.0, lon=-122.0, place="Portland"), photo(2, lat=45.01, lon=-122.0), photo(3, lat=10.0, lon=10.0), photo(4, lat=10.01, lon=10.0), photo(5)]
    clusters = places.assign_places(ps, 5)
    assert ps[1].place == "Portland" and ps[4].place is None
    (key, members), = clusters.items()
    assert len(members) == 2
    assert places.top_places(ps, {}, []) == [{"name": "Portland", "count": 2}]  # unnamed cluster hidden
    assert places.top_places(ps, {key: "The cabin"}, ["Portland"]) == [{"name": "The cabin", "count": 2}]


# --- output images ---
@pytest.mark.parametrize("ext", ["heic", "jpg", "png"])
def test_convert_strips_everything(tmp_path, ext):
    src, out, small = tmp_path / f"s.{ext}", tmp_path / "o.webp", tmp_path / "o-s.webp"
    icc = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    scene(3, (2000, 1000)).save(src, exif=exif_for(datetime(2026, 1, 1), (45.5, -122.6)), icc_profile=icc)
    before = Image.open(src).getexif()
    assert before.get_ifd(0x8825)  # the source really had GPS
    assert process.convert(src, out, small, 1600, 80) == (1600, 800)
    for f in (out, small):
        assert process.metadata_in(f) == []
        data = f.read_bytes()
        assert not any(tag in data for tag in (b"EXIF", b"XMP ", b"ICCP", b"iPhone"))


def test_convert_applies_orientation(tmp_path):
    im = Image.new("RGB", (400, 200), "blue")
    im.paste("red", (0, 0, 60, 200))  # left edge becomes the top edge after a 90 degree clockwise turn
    im.save(tmp_path / "s.jpg", exif=exif_for(None, None, orientation=6))
    assert process.convert(tmp_path / "s.jpg", tmp_path / "o.webp", tmp_path / "s.webp", 1600, 90) == (200, 400)
    r, _, b = Image.open(tmp_path / "o.webp").convert("RGB").getpixel((100, 20))
    assert r > 200 and b < 60


def test_verifier_catches_metadata(tmp_path):
    f = tmp_path / "x.webp"
    scene(1, (100, 100)).save(f, exif=exif_for(None, (45.5, -122.6)))
    assert "EXIF" in process.metadata_in(f)


def test_naming_by_location():
    class Towns:
        def look_up(self, lat, lon):
            return ("GR", "35", "Athens") if lat < 40 else ("US", "WY", "near Moran")

        def region(self, country, state):
            return "Wyoming"
    ps = [photo(1, lat=38.0, lon=23.7), photo(2, lat=44.5, lon=-110.5), photo(3, lat=42.0, lon=-106.0), photo(4), photo(5), photo(6, lat=42.0, lon=-106.0)]
    areas = [{"name": "The park", "box": [44, -111, 45, -110]}, {"name": "Greece", "region": "GR"}, {"name": "By hand", "photos": [ps[4].id]}]
    geo.name_photos(ps, areas, Towns())
    assert [p.place for p in ps] == ["Greece", "The park", "Wyoming", None, "By hand", "Wyoming"]
    rows = geo.count(ps, ps[:5])
    assert next(r for r in rows if r["place"] == "Wyoming") | {"towns": 0, "years": 0} == {"place": "Wyoming", "taken": 2, "unique": 1, "guessed": 0, "towns": 0, "years": 0}
    assert sum(r["taken"] for r in rows) == len(ps)


def test_missing_gps_is_filled_only_when_neighbours_agree():
    start = datetime(2026, 1, 1, 12)
    def at(i, hours, place=None):
        p = photo(i, place=place)
        p.taken = start + timedelta(hours=hours)
        return p
    ps = [at(1, 0, "A"), at(2, 1), at(3, 2, "A"), at(4, 3), at(5, 4, "B"), at(6, 30)]
    assert geo.fill_gaps(ps) == 1
    assert [p.place for p in ps] == ["A", "A", "A", None, "B", None] and ps[1].place_guessed
