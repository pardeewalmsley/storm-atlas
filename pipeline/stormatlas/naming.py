"""Storm naming for the UK / Ireland / Netherlands group (Met Office, Met Eireann, KNMI).

Official names come from naming anchors in names.json (see README). A storm that is not named yet
gets the next unused name on the list, marked provisional, when it meets a simple proxy for the
services' (impact-based) naming decision: the storm's peak wind is at least NEAR_LAND_WIND_KMH
while its centre is within NEAR_LAND_KM of the UK, Ireland or the Netherlands.
"""
from __future__ import annotations
import json, os
from datetime import datetime
import numpy as np
from .scene import haversine_km

GROUP = "UK/Ireland/Netherlands (Met Office, Met Éireann, KNMI)"
DEFAULT_SEASON = "2026/27"
DEFAULT_LIST = ["Austen", "Boelo", "Chloe", "Dano", "Evelyn", "Finn", "Gwendolyn", "Heather", "Ivy",
                "Jade", "Killian", "Laoise", "Miriam", "Nicola", "Olaf", "Phelim", "Ruban", "Shaun",
                "Theo", "Vesna", "Wende"]
NEAR_LAND_KM = 300.0
NEAR_LAND_WIND_KMH = 90.0

# Coast and border points (lat, lon) roughly every 50-100 km around Great Britain (with Orkney and
# Shetland), Ireland and the Netherlands. Distance to the nearest point stands in for distance to land.
REGION_POINTS = np.array([
    # Great Britain
    (50.07, -5.71), (50.20, -5.00), (50.35, -4.10), (50.60, -3.40), (50.60, -2.40), (50.75, -1.60),
    (50.80, -0.80), (50.75, 0.25), (51.10, 1.35), (51.40, 1.40), (51.80, 1.20), (52.50, 1.75),
    (52.95, 1.20), (52.95, 0.35), (53.60, 0.10), (54.10, -0.20), (54.60, -1.10), (55.00, -1.40),
    (55.60, -1.70), (56.00, -2.50), (56.30, -2.60), (56.70, -2.40), (57.15, -2.05), (57.60, -1.80),
    (57.70, -3.00), (58.00, -3.85), (58.60, -3.05), (58.60, -4.50), (58.60, -5.00), (58.50, -6.30),
    (58.20, -6.40), (57.50, -7.40), (57.50, -5.80), (56.90, -5.80), (56.30, -6.40), (55.65, -6.20),
    (55.30, -5.80), (54.65, -4.85), (54.90, -3.40), (54.40, -3.60), (53.80, -3.05), (53.40, -3.10),
    (53.40, -4.60), (52.80, -4.75), (52.40, -4.10), (51.90, -5.30), (51.60, -4.00), (51.20, -4.20),
    (50.80, -4.60), (59.00, -3.00), (59.90, -1.30), (60.40, -1.20), (60.80, -0.85),
    # Ireland
    (55.25, -7.30), (55.20, -6.10), (54.65, -5.55), (54.00, -6.10), (53.35, -6.10), (52.70, -6.20),
    (52.20, -6.35), (52.10, -7.10), (51.80, -8.30), (51.45, -9.80), (51.90, -10.40), (52.30, -9.90),
    (52.60, -9.80), (53.10, -9.50), (53.40, -10.10), (54.00, -10.00), (54.30, -9.40), (54.30, -8.60),
    (54.65, -8.75), (55.10, -8.30),
    # Netherlands
    (51.40, 3.40), (51.85, 3.95), (52.10, 4.25), (52.45, 4.55), (52.95, 4.75), (53.40, 5.30),
    (53.50, 6.20), (53.40, 7.00), (52.70, 7.05), (52.20, 6.90), (51.85, 6.00), (51.40, 6.20),
    (50.80, 5.70),
])


def distance_to_region_km(lat, lon):
    return float(haversine_km(lat, lon, REGION_POINTS[:, 0], REGION_POINTS[:, 1]).min())


def load_config(path_or_data=None):
    """names.json may be a plain list of anchors (old format) or
    {"season", "list", "used", "anchors"}. Missing keys fall back to the built-in 2026/27 list."""
    data = path_or_data
    if isinstance(data, str):
        data = json.load(open(data, encoding="utf-8")) if os.path.exists(data) else None
    if data is None:
        data = {}
    if isinstance(data, list):
        data = {"anchors": data}
    return dict(
        season=data.get("season", DEFAULT_SEASON),
        list=list(data.get("list", DEFAULT_LIST)),
        used=list(data.get("used", [])),
        anchors=list(data.get("anchors", [])),
    )


def first_qualifying_time(pts, *, max_km=NEAR_LAND_KM, min_wind_kmh=NEAR_LAND_WIND_KMH):
    """First track time when the storm is near the region with peak wind >= min_wind_kmh, else None."""
    for p in pts:
        if p.wind is None or p.wind * 3.6 < min_wind_kmh:
            continue
        if distance_to_region_km(p.lat, p.lon) <= max_km:
            return p.t
    return None


def apply_names(storms, cfg, max_km=500.0, max_h=12.0):
    """Officially named storms: attach each anchor {name, lat, lon, time} to the nearest track point."""
    for n in cfg["anchors"]:
        t = datetime.fromisoformat(n["time"].replace("Z", "+00:00"))
        best, bd = None, None
        for s in storms:
            for p in s["pts"]:
                if abs((p.t - t).total_seconds()) / 3600.0 > max_h:
                    continue
                d = float(haversine_km(p.lat, p.lon, n["lat"], n["lon"]))
                if d <= max_km and (bd is None or d < bd):
                    best, bd = s, d
        if best is not None:
            best["name"] = n["name"]
            best["name_status"] = "official"


def assign_names(storms, cfg):
    """Official names from anchors, then provisional names, in order of when each storm qualifies.
    Returns the names still unused after this run (for the manifest)."""
    for s in storms:
        s["name"], s["name_status"] = None, None
        s["qualifies_time"] = first_qualifying_time(s["pts"])
    apply_names(storms, cfg)
    taken = {n.lower() for n in cfg["used"]} | {n["name"].lower() for n in cfg["anchors"]}
    free = [n for n in cfg["list"] if n.lower() not in taken]
    for s in sorted((s for s in storms if s["name"] is None and s["qualifies_time"] is not None),
                    key=lambda s: s["qualifies_time"]):
        if not free:
            break
        s["name"], s["name_status"] = free.pop(0), "provisional"
    return free
