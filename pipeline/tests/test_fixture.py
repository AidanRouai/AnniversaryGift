"""End to end: fake export in, contact sheet and clean images out."""
import json
import re
import subprocess
from pathlib import Path

import pytest
from make_fixture import build
from wrapped.cli import main
from wrapped.sampling import look_back

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    out = tmp_path_factory.mktemp("fixture")
    build(out)
    config = out / "config.json"
    subprocess.run(["npx", "tsx", "scripts/emit-config.ts", "wrapped.config.example.ts", str(config)], cwd=ROOT, check=True)
    before = {p.name: p.read_bytes() for p in (out / "photos").iterdir()}
    args = ["--config", config, "--photos", out / "photos", "--work", out / "work", "--library", out / "library.json", "--geo", out / "geo",
            "--selections", out / "selections.json", "--media", out / "media", "--generated", out / "gen", "--source", "fixture"]
    args = [str(a) for a in args]
    assert main(["scan", *args]) == 0
    assert main(["media", *args, "--auto"]) == 0
    assert before == {p.name: p.read_bytes() for p in (out / "photos").iterdir()}, "the export must stay untouched"
    return out, args


def load(p):
    return json.loads(p.read_text())


def test_everything_is_accounted_for(run):
    out, _ = run
    skipped = {s["file"]: s["reason"].split(":")[0] for s in load(out / "work/report.json")["skipped"]}
    kept = {p["id"] for p in load(out / "work/scan.json")["photos"]}
    files = {p.name for p in (out / "photos").iterdir() if p.suffix != ".json"}
    assert files == kept | set(skipped) and not kept & set(skipped)
    assert skipped["broken.HEIC"] == "unreadable" and skipped["holiday.mp4"] == "video"
    assert {f for f, r in skipped.items() if r == "duplicate"} == {"burst_a (1).HEIC", "burst_b.HEIC", "burst_c.HEIC"} or \
        sum(r == "duplicate" for r in skipped.values()) == 3


def test_stats(run):
    s = load(run[0] / "work/stats.json")
    months = {m["month"]: m["count"] for m in s["perMonth"]}
    assert s["topMonth"]["month"] == "2026-06" and months["2026-04"] == months["2026-08"] == 0
    assert s["longestStreak"]["days"] >= 6 and s["undated"] == 1
    assert len(s["topPlaces"]) == 5
    assert s["total"] == sum(months.values()) + 1


def test_flags_reach_the_contact_sheet(run):
    html = (run[0] / "work/review.html").read_text()
    data = json.loads(re.search(r"const D=(.*);\n", html).group(1))
    flags = {p["id"]: p["flags"] for p in data["photos"]}
    assert "screenshot" in flags["chat.PNG"] and "blurry" in flags["soft.jpg"]
    assert sum(bool(f) for f in flags.values()) <= 4  # ordinary photos are not flagged
    assert len(data["clusters"]) == 1


def test_site_data_has_no_private_details(run):
    out, _ = run
    text = (out / "gen/story.json").read_text()
    assert "IMG_" not in text and "-33.8" not in text and '"lat' not in text and "spot-" not in text
    assert main(["verify", str(out / "media")]) == 0


def test_look_back(run):
    groups = load(run[0] / "gen/story.json")["lookBack"]
    assert {g["place"] for g in groups} == {"Seattle", "The coast", "Bend", "Hood River"}
    assert all(1 <= len(g["photos"]) <= 3 for g in groups)
    assert [g["photos"][0]["month"] for g in groups] == sorted(g["photos"][0]["month"] for g in groups)


def test_look_back_rules():
    def p(i, taken, place, flagged=False):
        return {"id": i, "taken": taken, "place": place, "spot": "spot-" + i, "flagged": flagged}
    photos = [p("a", "2024-05-01T10:00:00", "X"), p("b", "2024-05-02T10:00:00", "X", True), p("c", "2026-02-01T10:00:00", "X"),
              p("d", "2023-05-01T10:00:00", "Y"), p("e", "2024-05-03T10:00:00", "X"), p("f", None, "X")]
    cfg = {"before": "2026-01-01", "photosPerPlace": 1, "leaveOut": ["e"], "places": [{"name": "X"}, {"name": "Why", "from": ["spot-d"]}, {"name": "Z"}]}
    got = [(n, [q["id"] for q in g]) for n, g in look_back(photos, cfg, 1, set())]
    assert got == [("Why", ["d"]), ("X", ["a"]), ("Z", [])]


def test_selections_file_is_used(run):
    out, args = run
    picks = load(out / "work/selections.auto.json")["photos"][:4]
    picks[0]["caption"] = "hello"
    (out / "selections.json").write_text(json.dumps({"version": 1, "photos": picks}))
    assert main(["media", *args]) == 0
    photos = load(out / "gen/story.json")["photos"]
    assert len(photos) == 4 and photos[0]["caption"] == "hello"
    assert len([f for f in (out / "media").iterdir() if f.name[0] == "p"]) == 8  # old images are cleared
