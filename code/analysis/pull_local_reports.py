"""Pull the Smell MyCity reports near Calvert City again and keep every row (update of local_reports_2026.csv).

The request and the recipe are those of refit_calvert_inputs.local_reports (REFIT_PLAN.md s8, M20): reports from
420xx zip codes since 2026-01-01, kept when within 20 miles of the centre of the complex, dated in America/Chicago.
Two things are new: the window end is an argument, and the API's answer is saved untouched before anything is
filtered, so the rows can be read again if the servers go down.

Writes to refit_inputs/:
  smellmycity_420xx_raw_pulled_<UTC time>.json   the request that was sent and every row the API returned
  local_reports_2026_to_<MMDD>.csv               rows within 20 miles through <window_end>, columns as local_reports_2026.csv
and prints whether the rows through 2026-10-15 are those of the archived local_reports_2026.csv.

Exit code 2 means the API could not be reached and nothing was written.

Run: python pull_local_reports.py <window_end YYYY-MM-DD>
"""
import datetime as dt
import json
import os
import sys

import pandas as pd
import requests

REPO = "/path/to/weather-varaible-analysis"
sys.path.insert(0, REPO)
import odor_forecast_core as M  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "refit_inputs")
URL = "https://api.smellpittsburgh.org/api/v2/smell_reports"
TZ = "America/Chicago"
START = "2026-01-01"
RADIUS_MI = 20.0
ARCHIVED, ARCHIVED_END = "local_reports_2026.csv", "2026-10-15"
COLS = ["date", "observed_at", "zipcode", "latitude", "longitude", "dist_mi", "smell_value"]


def fetch(now):
    params = {"zipcodes": ",".join(str(z) for z in range(42001, 42100)),
              "start_time": int(pd.Timestamp(START, tz=TZ).timestamp()), "end_time": int(now.timestamp())}
    r = requests.get(URL, params=params, timeout=120)
    r.raise_for_status()
    return params, r.json()


def within_radius(rows):
    df = pd.DataFrame(rows)
    df["dist_mi"] = [M._pair_distance_miles(a, b, M.IND_LAT, M.IND_LON) for a, b in zip(df.latitude, df.longitude)]
    df = df[df.dist_mi <= RADIUS_MI].copy()
    df["date"] = pd.to_datetime(df.observed_at, unit="s", utc=True).dt.tz_convert(TZ).dt.strftime("%Y-%m-%d")
    return df[COLS]


def against_archive(new):
    """How the rows through the archived window compare with the archived file."""
    old = pd.read_csv(os.path.join(OUT, ARCHIVED))
    new = new[new.date <= ARCHIVED_END]
    key = ["observed_at", "zipcode", "smell_value"]
    both = old.merge(new, on=key, how="outer", suffixes=("_old", "_new"), indicator=True)
    shared = both[both._merge == "both"]
    moved = int(((shared.latitude_old - shared.latitude_new).abs().gt(1e-6)
                 | (shared.longitude_old - shared.longitude_new).abs().gt(1e-6)).sum())
    return {"archived": int(len(old)), "this_pull": int(len(new)), "in_both": int(len(shared)),
            "only_archived": int((both._merge == "left_only").sum()),
            "only_this_pull": int((both._merge == "right_only").sum()), "in_both_with_another_location": moved}


def main(end):
    now = dt.datetime.now(dt.timezone.utc)
    try:
        params, rows = fetch(now)
    except requests.RequestException as e:
        print("Smell MyCity API not reached:", type(e).__name__, str(e)[:160], flush=True)
        sys.exit(2)
    raw = f"smellmycity_420xx_raw_pulled_{now.strftime('%Y-%m-%dT%H%MZ')}.json"
    with open(os.path.join(OUT, raw), "w") as f:
        json.dump({"url": URL, "params": params, "pulled_at_utc": now.isoformat(timespec="seconds"), "rows": rows},
                  f, indent=1)
    print("wrote", raw, len(rows), flush=True)
    near = within_radius(rows)
    name = f"local_reports_2026_to_{end[5:7]}{end[8:10]}.csv"
    near[near.date <= end].to_csv(os.path.join(OUT, name), index=False)
    print("wrote", name, int((near.date <= end).sum()), "| within 20 miles after", end + ":", int((near.date > end).sum()))
    print(f"rows through {ARCHIVED_END} against {ARCHIVED}:", json.dumps(against_archive(near)))


if __name__ == "__main__":
    main(sys.argv[1])
