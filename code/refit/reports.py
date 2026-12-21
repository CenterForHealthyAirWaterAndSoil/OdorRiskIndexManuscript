"""Smell reports -> zip centroids, zip-hour cells and zip-day targets, from the raw exports only.

Rules copied from the original pipeline (fetch_weather_for_zips*.py, merge_smell_weather*.py), which the
2026-10-23 audit verified reproduce the old panels' report counts exactly:
  * zip code: clean_zip (int-cast string; blanks -> "unknown"); reports without a zip or coordinates dropped;
  * zip centroid: mean skewed latitude/longitude of all of that zip's reports;
  * report time: epoch seconds -> city local time, floored to the local wall-clock hour (the repeated
    fall-back hour merges into one cell, as in the original merge);
  * hourly smell_value_average: mean smell value of the reports in that zip-hour.
"""
import numpy as np
import pandas as pd


def clean_zip(z):
    try:
        if pd.isna(z):
            return "unknown"
        return str(int(float(z)))
    except (TypeError, ValueError):
        return str(z)


def load_reports(path, tz):
    """One row per raw report with zip, local time, local wall-clock hour and local date."""
    r = pd.read_csv(path, dtype={"zipcode": str}, low_memory=False)
    out = pd.DataFrame({
        "zipcode": r["zipcode"].map(clean_zip),
        "lat": pd.to_numeric(r["skewed latitude"], errors="coerce"),
        "lon": pd.to_numeric(r["skewed longitude"], errors="coerce"),
        "smell_value": pd.to_numeric(r["smell value"], errors="coerce"),
        "epoch": pd.to_numeric(r["epoch time"], errors="coerce"),
    })
    if out.epoch.isna().any() or out.smell_value.isna().any():
        raise ValueError(f"{path}: {int(out.epoch.isna().sum())} reports without a time and "
                         f"{int(out.smell_value.isna().sum())} without a smell value")
    local = pd.to_datetime(out.epoch, unit="s", utc=True).dt.tz_convert(tz)
    out["time_local"] = local
    out["hour_local"] = local.dt.tz_localize(None).dt.floor("h")
    out["date"] = out.hour_local.dt.strftime("%Y-%m-%d")
    return out


def select_reports(reports, zips, start, end):
    """Reports in the panel's zips and local-date window, plus a count of every dropped report by reason."""
    no_zip = (reports.zipcode == "unknown") | reports.lat.isna() | reports.lon.isna()
    before = ~no_zip & (reports.date < start)
    after = ~no_zip & (reports.date > end)
    other_zip = ~no_zip & ~before & ~after & ~reports.zipcode.isin(zips)
    dropped = {"before_start": int(before.sum()), "after_end": int(after.sum()),
               "zip_not_in_panel": int(other_zip.sum()), "no_zip_or_coordinates": int(no_zip.sum())}
    return reports[~(no_zip | before | after | other_zip)].copy(), dropped


def zip_hour_table(reports):
    """One row per zip x local wall-clock hour with at least one report."""
    r = reports.assign(is1=reports.smell_value == 1, v_excl1=reports.smell_value.where(reports.smell_value != 1))
    zh = r.groupby(["zipcode", "hour_local"]).agg(
        date=("date", "first"), n_reports=("smell_value", "size"), smell_value_mean=("smell_value", "mean"),
        smell_value_max=("smell_value", "max"), smell_value_sum=("smell_value", "sum"),
        n_reports_value1=("is1", "sum"), smell_value_mean_excl1=("v_excl1", "mean")).reset_index()
    zh["n_reports_value1"] = zh.n_reports_value1.astype(int)
    return zh


def zip_day_targets(zip_hours):
    """Zip x local day report counts and both burden versions, with and without value-1 reports.

    burden_hourly_mean = reports x mean over report hours of the hourly mean smell value (the original build);
    burden_count_weighted = reports x the count-weighted mean smell value = the sum of smell values.
    The _excl1 versions drop "just fine" (value 1) reports first.
    """
    g = zip_hours.groupby(["zipcode", "date"]).agg(
        n_reports=("n_reports", "sum"), n_report_hours=("n_reports", "size"),
        n_reports_value1=("n_reports_value1", "sum"), smell_value_sum=("smell_value_sum", "sum"),
        smell_value_max=("smell_value_max", "max"), smell_value_mean_hourly=("smell_value_mean", "mean"),
        smell_value_mean_hourly_excl1=("smell_value_mean_excl1", "mean")).reset_index()
    g["n_reports_excl1"] = g.n_reports - g.n_reports_value1
    g["burden_hourly_mean"] = g.n_reports * g.smell_value_mean_hourly
    g["burden_count_weighted"] = g.smell_value_sum.astype(float)
    g["burden_hourly_mean_excl1"] = (g.n_reports_excl1 * g.smell_value_mean_hourly_excl1).fillna(0.0)
    g["burden_count_weighted_excl1"] = (g.smell_value_sum - g.n_reports_value1).astype(float)
    return g


def zip_centroids(reports):
    """Zip -> mean report coordinates and report count, for zips with a code and coordinates."""
    ok = reports[(reports.zipcode != "unknown") & reports.lat.notna() & reports.lon.notna()]
    return (ok.groupby("zipcode").agg(lat=("lat", "mean"), lon=("lon", "mean"), n_reports_all=("smell_value", "size"))
            .sort_values("n_reports_all", ascending=False))
