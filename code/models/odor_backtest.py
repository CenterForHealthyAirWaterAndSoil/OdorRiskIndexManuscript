"""
Reproduce the deployed Odor Risk Index (ORI) for the 32 monitor sample dates, monitor-precise.

The live forecaster (weather-variable-analysis) scores ORI at census-tract centroids. For this
validation we score at the EXACT monitor coordinates, using Open-Meteo ERA5 archive weather and
the model's own `predict_ori` (copied into validation/odor_forecast_core.py, verbatim).

Unit note (verified against the tool's docs/data/historical.json): the model's BLH feature is in
FEET (~3600 for a ~1100 m layer). Open-Meteo returns BLH in meters UNLESS `precipitation_unit=inch`
is passed (which flips the whole length system to imperial). To match the tool we fetch metric
(temp in F, wind in mph, but NO precipitation_unit=inch), so BLH stays in meters, then convert
once (×3.28084). Precip is fetched in mm and converted to inches (÷25.4).

Outputs results/odor_daily.csv: date, site, ori_citywide, ori_proximity, + daily weather features.

Usage:
  python3 -m validation.odor_backtest --verify   # match tool's stored features on recent dates
  python3 -m validation.odor_backtest             # produce odor_daily.csv for the 32 sample dates
"""
import argparse
import csv
import json
import os
import sys

import numpy as np
import pandas as pd
import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# Standard weather source lives in the forecast repo (weather_history.py); see its DATA_SOURCES.md.
sys.path.insert(0, os.environ.get("WEATHER_REPO", "/path/to/weather-varaible-analysis"))
from validation import config as C
from validation import extract_monitors
from validation import odor_forecast_core as OM

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
M_TO_FT = 3.28084
MM_TO_IN = 1.0 / 25.4


def fetch_daily_features(lat, lon, start_date, end_date):
    """Daily model features from the project's standard ERA5 source.

    Delegates to weather-varaible-analysis/weather_history.daily_features: Open-Meteo ERA5 archive,
    gaps filled from Copernicus ERA5, local (Central) calendar days, and an error instead of NaN
    when anything is missing. Returns the same columns as before plus 'date'.
    """
    import weather_history
    d = weather_history.daily_features(lat, lon, start_date, end_date, tz="America/Chicago")
    return d.reset_index().rename(columns={"index": "date"})


def compute_ori_row(feat, lat, lon):
    """Return (ori_citywide, ori_proximity) for one daily feature row at (lat, lon)."""
    row = feat.to_dict()
    row["latitude"], row["longitude"] = lat, lon
    # city-wide: pure weather, no wind sector filter (spatially flat baseline)
    ori_city = OM.predict_ori(row, OM.COEFFS_PITTSBURGH, use_wind_filter=False)
    # proximity: integrated distance + continuous wind-alignment terms (uses IND_LAT/LON source)
    ori_prox = OM.predict_ori(row, OM.COEFFS_PITTSBURGH_PROXIMITY,
                              use_wind_filter=False, use_continuous_alignment=True)
    return round(ori_city, 1), round(ori_prox, 1)


def verify():
    """Compare our reproduced features to the tool's stored historical.json (tract 21157950102)."""
    hist_path = os.path.join("/path/to/weather-varaible-analysis/docs/data/historical.json")
    d = json.load(open(hist_path))
    dates = d["dates"]
    tract = "21157950102"
    tcoords = OM.LOCATIONS["TRACT 21157950102 (Tract Census Tract 9501.02, Marshall Co.)"]["coords"]
    ours = fetch_daily_features(tcoords[0], tcoords[1], dates[0], dates[-1]).set_index("date")
    print(f"Verify vs tool historical.json at tract {tract} ({len(dates)} days):")
    print(f"{'date':12s} {'feat':6s} {'tool':>9s} {'ours':>9s} {'Δ':>8s}")
    diffs = {k: [] for k in ["temp", "blh", "wind_speed", "rh", "pressure", "solar", "dtr"]}
    keymap = {"temp": "temperature", "blh": "boundary_layer_height", "wind_speed": "wind_speed",
              "rh": "relative_humidity", "pressure": "atmospheric_pressure",
              "solar": "solar_radiation", "dtr": "diurnal_temperature_range"}
    for dt in dates:
        if dt not in ours.index or dt not in d["features"]:
            continue
        tool = d["features"][dt].get(tract)  # features[date][tract][feat]
        if not tool:
            continue
        for sk, ok in keymap.items():
            diffs[sk].append(abs(tool[sk] - ours.loc[dt, ok]))
    for sk in diffs:
        arr = np.array(diffs[sk])
        if len(arr):
            print(f"  {sk:20s} mean|Δ|={arr.mean():.3f}  max|Δ|={arr.max():.3f}")
    print("\n(Small deltas = faithful reproduction; BLH/solar may differ slightly if the tool used "
          "the forecast endpoint's blended NWP vs our ERA5 archive.)")


def build_odor_targets():
    """Total-VOC-burden odor proxy per (site, date): sum of ALL measured canister species (ppbC =
    non-methane organic carbon), plus core-7 µg/m³ from observed_daily.csv. Writes odor_targets.csv."""
    import openpyxl
    wb = openpyxl.load_workbook(C.MONITOR_XLSX, read_only=True)
    ws = wb["Sheet1"]
    rows = ws.iter_rows(values_only=True)
    hdr = next(rows)
    idx = {h: k for k, h in enumerate(hdr)}
    site_by_aqs = {m["aqs_site"]: k for k, m in C.MONITOR_SITES.items()}
    agg = {}  # (site,date) -> [sum_ppbc, n_species]
    for r in rows:
        sk = site_by_aqs.get(str(r[idx["Site Num"]] or ""))
        if sk is None:
            continue
        val = r[idx["Arithmetic Mean"]]
        dl = r[idx["Date Local"]]
        date = dl.strftime("%Y-%m-%d") if hasattr(dl, "strftime") else str(dl)
        if val is None:
            continue
        v = max(float(val), 0.0)  # floor non-detects at 0
        a = agg.setdefault((sk, date), [0.0, 0])
        a[0] += v
        a[1] += 1

    core = pd.read_csv(os.path.join(C.RESULTS_DIR, "observed_daily.csv"))
    core["date"] = pd.to_datetime(core["date"]).dt.strftime("%Y-%m-%d")
    core_ug = core.groupby(["site", "date"])["value_ugm3"].sum().to_dict()

    out = []
    for (sk, date), (tot, n) in sorted(agg.items()):
        out.append({"date": date, "site": sk, "total_voc_ppbc": round(tot, 3),
                    "n_species": n, "core_voc_ugm3": round(core_ug.get((sk, date), 0.0), 4)})
    path = os.path.join(C.RESULTS_DIR, "odor_targets.csv")
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    print(f"Wrote {len(out)} rows -> {path}")
    tot = np.array([r["total_voc_ppbc"] for r in out])
    print(f"total_voc_ppbc: min {tot.min():.1f}  median {np.median(tot):.1f}  max {tot.max():.1f} "
          f"({out[0]['n_species']} species summed)")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--targets", action="store_true", help="build odor_targets.csv (total VOC burden)")
    args = ap.parse_args()
    if args.verify:
        verify()
        return
    if args.targets:
        build_odor_targets()
        return

    dates = extract_monitors.sample_dates()
    start, end = min(dates), max(dates)
    rows = []
    for site_key, m in C.MONITOR_SITES.items():
        print(f"[{site_key}] fetching ERA5 archive {start}..{end} at ({m['lat']}, {m['lon']}) ...")
        feats = fetch_daily_features(m["lat"], m["lon"], start, end).set_index("date")
        for dt in dates:
            if dt not in feats.index:
                print(f"  WARN no weather for {dt}")
                continue
            f = feats.loc[dt]
            ori_city, ori_prox = compute_ori_row(f, m["lat"], m["lon"])
            rows.append({
                "date": dt, "site": site_key,
                "ori_citywide": ori_city, "ori_proximity": ori_prox,
                "wind_speed_mph": round(float(f["wind_speed"]), 2),
                "wind_dir_deg": round(float(f["wind_direction"]), 1),
                "blh_ft": round(float(f["boundary_layer_height"]), 1),
                "temp_f": round(float(f["temperature"]), 1),
                "rh_pct": round(float(f["relative_humidity"]), 1),
                "pressure_hpa": round(float(f["atmospheric_pressure"]), 1),
                "precip_in": round(float(f["precipitation"]), 3),
                "diurnal_range_f": round(float(f["diurnal_temperature_range"]), 1),
                "solar_wm2": round(float(f["solar_radiation"]), 1),
            })
    os.makedirs(C.RESULTS_DIR, exist_ok=True)
    path = os.path.join(C.RESULTS_DIR, "odor_daily.csv")
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    ori = np.array([r["ori_citywide"] for r in rows])
    print(f"\nWrote {len(rows)} rows -> {path}")
    print(f"ORI city-wide: min {ori.min():.1f}  median {np.median(ori):.1f}  max {ori.max():.1f}")


if __name__ == "__main__":
    main()
