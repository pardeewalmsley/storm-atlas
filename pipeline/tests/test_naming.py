from datetime import datetime, timedelta, timezone
from stormatlas.synth import make_scene
from stormatlas.analyse import analyse, storm_to_json
from stormatlas.naming import distance_to_region_km, load_config, first_qualifying_time
from stormatlas.track import Point

CFG = {"list": ["Austen", "Boelo", "Chloe", "Dano"], "used": ["Austen", "Boelo"], "anchors": []}


def test_distance_to_region():
    assert distance_to_region_km(52.5, -1.5) < 150      # Midlands
    assert distance_to_region_km(53.4, -8.0) < 150      # central Ireland
    assert distance_to_region_km(52.2, 5.3) < 100       # Netherlands
    assert distance_to_region_km(48.4, -4.5) > 150      # Brest, France
    assert distance_to_region_km(55.0, -30.0) > 1000    # mid-Atlantic


def test_load_config_accepts_old_list_format_and_defaults():
    cfg = load_config([{"name": "X", "lat": 1, "lon": 2, "time": "2026-11-14T12:00:00Z"}])
    assert cfg["anchors"][0]["name"] == "X" and cfg["list"][:3] == ["Austen", "Boelo", "Chloe"]
    assert load_config("does-not-exist.json")["used"] == []


def test_rule_needs_both_strong_wind_and_proximity():
    t0 = datetime(2026, 11, 14, tzinfo=timezone.utc)
    near_weak = [Point(t0, 55.0, -9.0, 980, wind=80 / 3.6)]
    far_strong = [Point(t0, 55.0, -30.0, 960, wind=120 / 3.6)]
    near_strong = [Point(t0, 55.0, -30.0, 960, wind=120 / 3.6), Point(t0 + timedelta(hours=3), 55.0, -9.0, 960, wind=95 / 3.6)]
    assert first_qualifying_time(near_weak) is None
    assert first_qualifying_time(far_strong) is None
    assert first_qualifying_time(near_strong) == t0 + timedelta(hours=3)


def test_demo_uk_storm_gets_next_name_provisionally():
    storms = analyse(make_scene(), names=CFG)
    named = [s for s in storms if s["name"]]
    assert [(s["name"], s["name_status"]) for s in named] == [("Chloe", "provisional")]
    j = storm_to_json(named[0])
    assert j["name_status"] == "provisional" and j["qualifies"]


def test_official_anchor_wins_and_shifts_provisional_names():
    sc = make_scene()
    base = analyse(sc, names=CFG)
    bomb = next(s for s in base if s["bomb"])
    p = bomb["pts"][5]
    cfg = dict(CFG, anchors=[dict(name="Chloe", lat=p.lat, lon=p.lon, time=p.t.isoformat())])
    storms = analyse(sc, names=cfg)
    got = sorted((s["name"], s["name_status"]) for s in storms if s["name"])
    assert got == [("Chloe", "official"), ("Dano", "provisional")]
