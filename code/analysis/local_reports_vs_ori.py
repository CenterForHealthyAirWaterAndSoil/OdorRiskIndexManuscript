"""Local Smell MyCity reports near Calvert City against the ORI (co-author request, December 2026; descriptive).

Extends the refit plan's descriptive line on local odor reports (REFIT_PLAN.md s8, M20; score_refit.local_reports_line)
with the count the co-authors asked for: how many odor reports were filed on days the ORI put over the alert line.
Written before the alert-line count was computed:

  Reports     Smell MyCity reports from 420xx zip codes within 20 miles of the centre of the complex (M20), from
              2026-01-01 to the end of the window. An odor report is one rated 2 to 5 (as in training).
  ORI         the refit on ERA5 inputs for the Calvert grid cell (same sources and daily recipe as the paper), with
              proximity and wind alignment computed at each report's own (privacy-skewed) location; probability =
              logistic(Calvert constant + linear predictor), as scored at the monitors.
  Statistics  (1) M20, unchanged: the percentile of each odor report's day among all days in the window at that
                  spot; median and IQR (0.5 = report days rank like any other day).
              (2) New: the share of odor reports filed on days over the alert line (probability > 14.789%) at the
                  report's location, beside the share of all window days over the line at those same locations.
              (3) The same two numbers per distinct day at the most-reported spot, with a permutation p (10,000
                  shuffles of which days carried a report) for the difference in mean ORI rank.
  Sensitivity windows, fixed here: (a) the whole window; (b) only days after the model's training cutoff
              (2026-06-06 onward); (c) as (b) without 2026-07-31 to 2026-08-31, when online ads inviting reports
              were shown on days the forecast was high; (d) as (b) without the most-reported spot.
  Added 2026-12-17, after the numbers above were known (DEVIATIONS 46, so not pre-specified):
              (4) Fisher's exact test, two-sided, on the distinct days of (3): report day or not, against ORI over
                  the alert line or not, at the most-reported spot.
  Nothing here is a test of the model: there are few reports and most come from one household.

Run: python local_reports_vs_ori.py <reports.csv> <era5_cell_daily_2026.csv> <window_end YYYY-MM-DD> <out.json>
"""
import json
import os
import sys

import numpy as np
import pandas as pd

import score_refit as S

ALERT = 0.1478901674523939            # training_panel_v2/fit/results.json threshold.pooled_equal_city_weight
SEED = 20261217


def prob_series(cd, lat, lon, b, t0, const):
    g = S.with_source_terms(cd.copy(), lat, lon)
    lp = S.refit_lp(g, b, t0)
    return pd.Series(1 / (1 + np.exp(-(const + lp))), index=g.date.values)


def summarize(odor, cd, b, t0, const, label):
    """odor: odor reports (date, latitude, longitude); cd: the window's ERA5 days."""
    days = set(cd.date)
    odor = odor[odor.date.isin(days)]
    if odor.empty:
        return {"label": label, "odor_reports": 0}
    pct, over, base = [], [], []
    for _, r in odor.iterrows():
        p = prob_series(cd, r.latitude, r.longitude, b, t0, const)
        pct.append(float((p < p[r.date]).mean() + 0.5 * (p == p[r.date]).mean()))
        over.append(bool(p[r.date] > ALERT))
        base.append(float((p > ALERT).mean()))
    return {"label": label, "window": [cd.date.min(), cd.date.max()], "window_days": int(len(cd)),
            "odor_reports": int(len(odor)), "odor_report_days": int(odor.date.nunique()),
            "median_percentile_of_report_day": round(float(np.median(pct)), 3),
            "iqr": [round(float(np.percentile(pct, 25)), 3), round(float(np.percentile(pct, 75)), 3)],
            "odor_reports_on_days_over_alert_line": int(sum(over)),
            "share_of_odor_reports_over_line": round(float(np.mean(over)), 3),
            "share_of_window_days_over_line_at_report_locations": round(float(np.mean(base)), 3)}


def day_level(odor, cd, b, t0, const, lat, lon, rng, label):
    """One location, distinct days: report days against the other days in the window."""
    p = prob_series(cd, lat, lon, b, t0, const)
    rep = p.index.isin(set(odor.date))
    if rep.sum() == 0 or rep.sum() == len(p):
        return {"label": label, "report_days": int(rep.sum())}
    rk = p.rank(pct=True).to_numpy()
    obs = rk[rep].mean() - rk[~rep].mean()
    null = np.array([(lambda m: rk[m].mean() - rk[~m].mean())(rng.permutation(rep)) for _ in range(10000)])
    from scipy.stats import fisher_exact, mannwhitneyu
    u = mannwhitneyu(p[rep], p[~rep]).statistic
    over_ = (p > ALERT).to_numpy()
    table = [[int((rep & over_).sum()), int((rep & ~over_).sum())], [int((~rep & over_).sum()), int((~rep & ~over_).sum())]]
    odds, p_fisher = fisher_exact(table, alternative="two-sided")
    return {"label": label, "location": [round(lat, 4), round(lon, 4)], "window_days": int(len(p)),
            "report_days": int(rep.sum()), "auc": round(float(u / (rep.sum() * (~rep).sum())), 3),
            "p_permutation": round(float((np.sum(np.abs(null) >= abs(obs)) + 1) / 10001), 4),
            "report_days_over_line": int((p[rep] > ALERT).sum()),
            "share_report_days_over_line": round(float((p[rep] > ALERT).mean()), 3),
            "other_days_over_line": int((p[~rep] > ALERT).sum()),
            "share_other_days_over_line": round(float((p[~rep] > ALERT).mean()), 3),
            "share_all_days_over_line": round(float((p > ALERT).mean()), 3),
            "fisher_table_report_by_over_line": table, "fisher_odds_ratio": round(float(odds), 3),
            "p_fisher_two_sided": round(float(p_fisher), 4)}


def main(rep_path, era5_path, end, out_path):
    fits, t0, const, manifest = S.load_refit()
    b = fits["main"]
    rep = pd.read_csv(rep_path)
    rep = rep[rep.date <= end]
    cd = pd.read_csv(era5_path)
    cd = cd[cd.date <= end].copy()
    mean_p = json.load(open(os.path.join(S.INP, "era5_cell_provenance.json")))["pressure_mean_hpa_2018_2026"]
    cd["pressure_anomaly"] = cd.atmospheric_pressure - mean_p
    odor = rep[rep.smell_value >= 2].copy()
    odor["spot"] = odor.latitude.round(2).astype(str) + "," + odor.longitude.round(2).astype(str)
    top = odor.spot.value_counts().index[0]
    top_lat, top_lon = odor[odor.spot == top][["latitude", "longitude"]].median()
    after = cd[cd.date >= "2026-06-06"]
    no_ads = after[(after.date < "2026-07-31") | (after.date > "2026-08-31")]
    rng = np.random.default_rng(SEED)
    out = {"reports_file": os.path.basename(rep_path), "window_end": end, "alert_line_probability": ALERT, "seed": SEED,
           "reports_within_20_mi": int(len(rep)), "odor_reports_value_2_to_5": int(len(odor)),
           "by_zip_code": rep.zipcode.astype(str).value_counts().to_dict(),
           "odor_by_zip_code": odor.zipcode.astype(str).value_counts().to_dict(),
           "most_reported_spot": {"rounded_location": top, "odor_reports": int((odor.spot == top).sum()),
                                  "share_of_odor_reports": round(float((odor.spot == top).mean()), 3)},
           "report_level": [summarize(odor, cd, b, t0, const, "a. whole window (M20)"),
                            summarize(odor, after, b, t0, const, "b. after the training cutoff (2026-06-06 on)"),
                            summarize(odor, no_ads, b, t0, const, "c. as b, without the ad campaign (07-31 to 08-31)"),
                            summarize(odor[odor.spot != top], after, b, t0, const, "d. as b, without the most-reported spot")],
           "day_level_most_reported_spot": [
               day_level(odor[odor.spot == top], cd, b, t0, const, top_lat, top_lon, rng, "a. whole window"),
               day_level(odor[odor.spot == top], after, b, t0, const, top_lat, top_lon, rng, "b. after the training cutoff"),
               day_level(odor[odor.spot == top], no_ads, b, t0, const, top_lat, top_lon, rng, "c. as b, without the ad campaign")],
           "note": "Descriptive only: few reports, mostly one household."}
    json.dump(out, open(out_path, "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
