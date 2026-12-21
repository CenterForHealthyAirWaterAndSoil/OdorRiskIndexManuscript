"""Daily citywide report counts against weather in the two training cities (co-author request, December 2026).

A co-author asked how the p values for the Pittsburgh correlations in the paper were derived and where the Louisville
correlations were. This script gives both cities from the refit's own training panel
(training_panel_v2/zip_day_panel.parquet, the panel's sparse_reporting_period days left out):

  Daily table   reports summed over the city's zip codes; each weather variable averaged over the zip codes.
  rho, p        Spearman's rho across all days with the standard two-sided p (scipy.stats.spearmanr). This is the
                test behind "p < 0.001" in the paper.
  p_shift       A check that allows for one day resembling the next: the weather series is slid in time by 30 or
                more days (every third shift, wrapped around) and rho recomputed; p_shift is the share of shifts with
                |rho| at least as large as observed. It keeps each series' own autocorrelation and seasonality.

Descriptive; added after the main results were known. Output: citywide_weather_correlations_check.json
"""
import json
import os

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
PANEL = "/path/to/weather-varaible-analysis/training_panel_v2/zip_day_panel.parquet"
VARS = ["diurnal_temperature_range", "boundary_layer_height", "wind_speed", "temperature", "solar_radiation",
        "atmospheric_pressure", "relative_humidity", "precipitation"]
EXPECT = {"pgh": (3078, 107, 108019), "lou": (2654, 36, 10320)}      # days, zip codes, reports (as in the paper)


def daily(panel, city):
    q = panel[(panel.city == city) & ~panel.sparse_reporting_period.astype(bool)]
    d = q.groupby("date").agg(complaints=("n_reports", "sum"), **{v: (v, "mean") for v in VARS}).reset_index()
    got = (len(d), q.zipcode.nunique(), int(d.complaints.sum()))
    assert got == EXPECT[city], (city, got)
    return d.sort_values("date").reset_index(drop=True)


def main():
    panel = pd.read_parquet(PANEL)
    out = {"panel": os.path.basename(PANEL), "shift_rule": "shifts of 30 days or more, every third shift, wrapped"}
    for city in ("pgh", "lou"):
        d = daily(panel, city)
        y = d.complaints.to_numpy()
        n = len(d)
        shifts = np.arange(30, n - 30)[::3]
        res = {}
        for v in VARS:
            x = d[v].to_numpy()
            rho, p = spearmanr(x, y)
            null = np.array([spearmanr(np.roll(x, s), y)[0] for s in shifts])
            res[v] = {"rho": round(float(rho), 3), "p": float(f"{p:.3g}"),
                      "p_shift": round(float((np.sum(np.abs(null) >= abs(rho)) + 1) / (len(null) + 1)), 4)}
        out[city] = {"days": n, "first": str(d.date.min())[:10], "last": str(d.date.max())[:10],
                     "reports": int(y.sum()), "mean_reports_per_day": round(float(y.mean()), 2),
                     "share_days_without_a_report": round(float((y == 0).mean()), 3),
                     "shifts": int(len(shifts)), "variables": res}
        print(city, n, "days")
        for v in VARS:
            print(f"  {v:28s} rho {res[v]['rho']:+.3f}  p {res[v]['p']:.2g}  p_shift {res[v]['p_shift']:.4f}")
    json.dump(out, open(os.path.join(HERE, "citywide_weather_correlations_check.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
