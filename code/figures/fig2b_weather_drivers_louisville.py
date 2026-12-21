"""Louisville version of the 8-panel weather figure (co-author request, December 2026).

Same recipe as fig2_weather_drivers.py, for the Louisville zip codes of the refit's training panel
(training_panel_v2/zip_day_panel.parquet): the 36 zip codes on the days used in training (2019-03-01 to 2026-06-05,
the panel's sparse_reporting_period days left out), reports summed over the zip codes, each weather variable averaged
over the zip codes, 20 bins with the same number of days in each. Daily Spearman rho and p (scipy.stats.spearmanr,
two-sided, all days, unbinned) are written to the data CSV and to louisville_citywide_daily.csv's companion printout.

Outputs: 06_figures/supplementary/FigS_weather_drivers_8panel_louisville.{png,pdf} + _data.csv,
         02_analysis_datasets/louisville_citywide_daily.csv
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import figstyle  # noqa: E402
import fig2_weather_drivers as F  # noqa: E402

import pandas as pd  # noqa: E402
from scipy.stats import spearmanr  # noqa: E402

PANEL_OUT = os.path.join(figstyle.PKG, "02_analysis_datasets", "louisville_citywide_daily.csv")


def citywide_daily():
    p = pd.read_parquet(F.SRC)
    p = p[(p.city == "lou") & ~p.sparse_reporting_period.astype(bool)]
    assert p.zipcode.nunique() == 36 and len(p) == 95544, (p.zipcode.nunique(), len(p))
    daily = p.groupby("date").agg(
        n_zip_codes=("zipcode", "nunique"), complaints=("n_reports", "sum"),
        temperature=("temperature", "mean"), temp_min=("temp_min", "mean"), temp_max=("temp_max", "mean"),
        diurnal_temperature_range=("diurnal_temperature_range", "mean"), precipitation=("precipitation", "mean"),
        wind_speed=("wind_speed", "mean"), relative_humidity=("relative_humidity", "mean"),
        atmospheric_pressure=("atmospheric_pressure", "mean"), solar_radiation=("solar_radiation", "mean"),
        boundary_layer_height=("boundary_layer_height", "mean")).reset_index()
    assert daily[[k for k, *_ in F.VARIABLES]].notna().all().all(), "a day lacks a weather value"
    assert len(daily) == 2654 and int(daily.complaints.sum()) == 10320, (len(daily), daily.complaints.sum())
    return daily


def main():
    figstyle.setup()
    daily = citywide_daily()
    print(f"N = {len(daily)} days ({daily['date'].min()} to {daily['date'].max()}), {int(daily.complaints.sum())} reports")
    stats = {}
    for key, *_ in F.VARIABLES:
        rho, p = spearmanr(daily[key], daily["complaints"])
        stats[key] = (rho, p)
        print(f"{key:28s} {rho:+7.3f} {p:10.2e}")
    os.makedirs(os.path.dirname(PANEL_OUT), exist_ok=True)
    daily.round(4).to_csv(PANEL_OUT, index=False)
    print("saved", PANEL_OUT)
    F.draw(daily, [k for k, *_ in F.VARIABLES], stats, "FigS_weather_drivers_8panel_louisville", supplementary=True)


if __name__ == "__main__":
    main()
