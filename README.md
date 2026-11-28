# Storm Atlas: North Atlantic winter storm tracker

A zoom.earth-style map for **extratropical** North Atlantic storms, built on free
[ECMWF open data](https://www.ecmwf.int/en/forecasts/datasets/open-data) (IFS or AIFS, 0.25°, CC BY 4.0).

* **pipeline/** (Python): downloads the latest 00z/12z forecast, finds closed pressure minima at every step,
  links them into tracks, measures peak wind/waves and 24 h deepening (explosive "bomb" flag, ≥24 hPa/24 h scaled to 60°N),
  and writes `web/data/manifest.json` plus three small binary grids (MSLP, 10 m wind, wave height).
* **web/** (Leaflet, no build step): isobars with labels, wind or wave raster, L markers, forecast tracks, time slider
  (play, ←/→, space), storm panel showing only named or likely-named storms, with an **Episode data** block (name, dates, max wind, min pressure, ready for a title card),
  units switch, base maps (offline land / light / NASA GIBS satellite), URL-shareable state.

> **Important.** Tracks are *model-derived*: automatically detected pressure minima in forecast data. They are **not**
> official analyses. For published positions and pressures use NOAA OPC, Met Office or DWD charts.
> The bundled demo (`web/data`) is **synthetic** (invented storms) and shows a banner saying so.

## Quick start

```bash
pip install -e "pipeline[dev]"
cd pipeline
python -m stormatlas demo --out ../web/data          # synthetic data, works offline
# or real data:
python -m stormatlas fetch --stride 2 --out ../web/data      # --source aws|azure|google if ecmwf is busy
python -m stormatlas fetch --model aifs-single --out ../web/data   # AI model (no wave data)

cd ../web && python -m http.server 8000                # open http://localhost:8000
```
`--stride 2` thins the exported grid to 0.5° (about 2.6 MB per field for 49 steps); detection always runs at full resolution.

Local GRIB2 files: `python -m stormatlas process file1.grib2 file2.grib2 --out ../web/data`.

## Named storms only
The map shows only storms with a name from the **UK / Ireland / Netherlands** list (Met Office, Met Éireann, KNMI).
All lows are still detected and written to the manifest; the web app hides the unnamed ones.

* **Official names**: add an anchor per named storm (approximate position and time) under `anchors` in `names.json`.
  It attaches to the nearest track within 500 km / 12 h.
* **Provisional names**: a storm that is not named yet but meets the rule gets the next unused name on the list,
  shown with a `?` and a PROVISIONAL badge. Rule (in `pipeline/stormatlas/naming.py`): peak 10 m wind (within 500 km
  of the centre) of at least 90 km/h while the centre is within 300 km of the UK, Ireland or the Netherlands.
  The services actually name storms by expected impact (amber/red warnings), so this is an approximation, and the
  real name may differ.
* **Keep `names.json` up to date**: move each name to `used` once the services have given it (Austen and Boelo so far
  in 2026/27), and replace `list` at the start of each season. The CLI reads `../names.json` by default
  (`--names` to change it); `names.example.json` shows an anchor.

## Automatic updates and hosting (free)
`.github/workflows/update.yml` runs twice a day, tests, fetches the new forecast and publishes `web/` to GitHub Pages.
Enable *Settings → Pages → Source: GitHub Actions*.

## Tests
```bash
cd pipeline && pytest -q                 # tracker, naming, GRIB reader, exporter (19 tests)
npm i playwright && node tests/e2e/smoke.js    # headless-browser smoke test of the UI
```

## How detection works
1. Smooth MSLP lightly; take local minima within ±2°; keep those < 1015 hPa and north of 25°N.
2. Require a *closed* low: all 8 points on a 3.5° ring higher than the centre, mean ≥ 2 hPa higher.
3. Sub-grid centre by parabolic fit; central pressure from the raw grid.
4. Link frame to frame (nearest to constant-velocity prediction, gate ≥ 300 km or 100 km/h, bridges one missed step).
5. Drop tracks shorter than 12 h / 4 points / 400 km travel or never below 1008 hPa. This removes semi-permanent features such as the Icelandic Low.

Limits: one forecast run = at most 6 days of track, no observed history (a later improvement is stitching successive analyses);
no fronts; highs are not marked; intensity of small, fast cyclones is smoothed at 0.25°; the tracker does not split/merge systems;
the first-time ECMWF download and wave-stream request could not be tested from the build sandbox (no network access),
so run `fetch` once and report any error (the GRIB reader itself is tested on generated GRIB2 files).

## Data credits
Contains ECMWF open data (CC BY 4.0). Optional satellite base map: NASA EOSDIS GIBS. Land outlines: Natural Earth via world-atlas.
Leaflet (BSD-2) and topojson-client (ISC) are vendored in `web/vendor`.
