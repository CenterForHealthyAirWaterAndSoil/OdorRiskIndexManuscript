"""Save the numbers printed in the paper that no results file held (DEVIATIONS 48, post hoc, descriptive).

Nineteen numbers in the manuscript (ORI_17Dec2026_NW v6) were right when recomputed but were only printed to the
screen by the script that made them, or were worked out for a different sample than the one the paper names. This
script recomputes each of them from the saved analysis files, with the rules of the script it came from, and writes
them to one file. Nothing is refit and no analysis file is changed.

  A  The ORI at each community monitor on its own, 141 dates                 (section 3.2)
     rule of score_refit.within_rho: Spearman rho between the ORI and the measured level at one monitor
  B  The ORI at LWD, every 2023 to 2025 LWD sample                          (section 3.2)
     refit_calvert_results.json holds LWD only for the dates of the first analysis plan (150 samples); the paper
     gives all 180. The p value in the paper is the two-sided Spearman p; the shuffled-date p of score_refit.site_perm
     is saved beside it.
  C  The ORI at the older monitors by period (2011-2014, 2015-2019, 2020-2022)  (section 3.2)
     older_monitors/c_results.json by_block holds this for the earlier ORI only; rule of score_nov2026_c.mean_rho
  D  The ORI with its wind alignment term taken out, 141 dates               (section 3.3)
     drop_louisville_check.py prints this and does not save it
  E  HYSPLIT at each community monitor on its own, 141 dates, and the share of detected samples whose prediction is
     within a factor of 10 of the measurement                                 (section 3.3, Figure S9)
     04_code/figures/calvert_figures.py (Calvert_Publication_Package) prints these and does not save them
  F  The time-shift check on the daily report and weather correlations, with every shift of 30 days or more
     (section 3.1). citywide_weather_correlations_check.py used every third shift (1,006 in Pittsburgh), so the
     smallest p it could give was 1/1,007. Here every shift is used and the number of shifts with a correlation at
     least as large as the observed one is saved, so "p < 0.001" can be read off directly.

  G  Four printed values whose saved result, kept to three decimals, ends in 5 (0.445, 0.495, 0.305, 0.325), so the
     saved file cannot show which way they round. They are recomputed here with every digit: the earlier ORI at the
     two community monitors (Table S1, rule of score_all_dates.exact), the earlier ORI at the older monitors
     (Table S1, rule of score_nov2026_c.mean_rho), and the share of days over the alert line at the report
     locations (section 3.2; local_reports_vs_ori.py run as it stands with its rounding switched off and its output
     kept in memory).
  The two tables of score differences are covered the same way by table_s2_unrounded.py and table_s3_unrounded.py.

Each value is stored unrounded next to the number as printed in the paper, and the script stops if any of them no
longer rounds to the printed number.

Output: paper_numbers_saved.json
Run: ~/weather-varaible-analysis/.venv/bin/python paper_numbers_saved.py
"""
import contextlib
import io
import json
import os
import tempfile

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

import citywide_weather_correlations_check as W
import local_reports_vs_ori as L

HERE = os.path.dirname(os.path.abspath(__file__))
COEF = "/path/to/weather-varaible-analysis/training_panel_v2/fit/coefficients.csv"
SEED, B_PERM = 20261220, 10000
RES = ["elementary", "johnson_riley"]
IN_PLANT = {"21-157-0021", "21-157-0014"}                     # LWD and TVA Substation (score_nov2026_c.IN_PLANT)
TERMS = ["temp_c", "temp_c2", "diurnal_temperature_range", "relative_humidity", "wind_speed", "boundary_layer_height",
         "solar_radiation", "precipitation", "pressure_anomaly", "multi_source_exposure", "wind_align_weighted"]
# ppbC to ug/m3 as in calvert_figures.py: ppb = ppbC / carbons, ug/m3 = ppb * molecular weight / 24.45
UG = {"vc": (2, 62.5), "benzene": (6, 78.1)}
HYSPLIT = {"vc": "p_vinyl_chloride", "benzene": "p_benzene"}
POLL = ["vc", "benzene"]


def rho(x, y):
    return float(spearmanr(x, y)[0])


def within_monitor(d, col, y, by="site"):
    """Mean of the monitors' own rho (monitors where the pollutant never varies are left out), and each monitor's rho."""
    each = {s: rho(g[col], g[y]) for s, g in d.dropna(subset=[y]).groupby(by) if g[y].nunique() > 1}
    return float(np.mean(list(each.values()))), each


def main():
    out = {"seed": SEED, "note": "DEVIATIONS 48. Values are unrounded; 'paper' is the number as printed."}
    a = pd.read_csv(os.path.join(HERE, "all_dates_monitor_days.csv"))
    a = a[a.site.isin(RES)]
    assert a.date.nunique() == 141 and len(a) == 282 and a[POLL].notna().all().all()

    # ---- A. the ORI at each community monitor, 141 dates
    paper_a = {"elementary": {"vc": 0.35, "benzene": 0.48}, "johnson_riley": {"vc": 0.49, "benzene": 0.42}}
    out["A_ori_each_monitor_141_dates"] = {
        s: {y: {"rho": rho(g.f_refit, g[y]), "n": int(len(g)), "paper": paper_a[s][y]} for y in POLL}
        for s, g in a.groupby("site")}

    # ---- B. the ORI at LWD, every 2023-2025 LWD sample
    m = pd.read_csv(os.path.join(HERE, "refit_calvert_monitor_days.csv"))
    lwd = m[m.site == "lwd"]
    assert lwd.date.min() >= "2023-01-01" and lwd.date.max() <= "2025-12-31"
    rng = np.random.default_rng(SEED)
    paper_b = {"vc": (0.10, 0.16), "benzene": (0.15, 0.046)}
    out["B_ori_lwd_all_samples"] = {}
    for y in POLL:
        g = lwd.dropna(subset=[y])
        r, p = spearmanr(g.f_refit, g[y])
        null = np.array([spearmanr(rng.permutation(g.f_refit.values), g[y].values)[0] for _ in range(B_PERM)])
        out["B_ori_lwd_all_samples"][y] = {
            "rho": float(r), "p_spearman_two_sided": float(p),
            "p_shuffled_dates": float((np.sum(np.abs(null) >= abs(r) - 1e-12) + 1) / (B_PERM + 1)),
            "shuffles": B_PERM, "n": int(len(g)), "first_date": g.date.min(), "last_date": g.date.max(),
            "paper": {"rho": paper_b[y][0], "p": paper_b[y][1], "n": 180}}

    # ---- C. the ORI at the older community monitors, by period
    c = pd.read_csv(os.path.join(HERE, "older_monitors", "c_monitor_days.csv"))
    c = c[~c.site_id.isin(IN_PLANT)]
    assert c.site_id.nunique() == 5 and c.date.nunique() == 621 and len(c) == 1396, (c.site_id.nunique(), len(c))
    blocks = {}
    for blk, g in c.groupby("block"):
        blocks[blk] = {}
        for y in POLL:
            mean, each = within_monitor(g, "f_refit", y, by="site_id")
            blocks[blk][y] = {"rho": mean, "per_monitor": each, "monitors": len(each),
                              "monitor_days": int(g[y].notna().sum()), "dates": int(g.dropna(subset=[y]).date.nunique())}
    out["C_ori_older_monitors_by_period"] = {
        "periods": blocks,
        "range": {y: [min(b[y]["rho"] for b in blocks.values()), max(b[y]["rho"] for b in blocks.values())] for y in POLL},
        "paper": {"vc": [0.33, 0.42], "benzene": [0.37, 0.41]}}

    # ---- D. the ORI with its wind alignment term taken out, 141 dates
    coef = pd.read_csv(COEF)
    b = coef[coef.fit == "main"].set_index("term").coef
    lp = sum(b[t] * a[t] for t in TERMS)
    assert np.allclose(lp, a.lp_refit), "the saved ORI is not these coefficients times these terms"
    a = a.assign(lp_no_alignment=a.lp_refit - b["wind_align_weighted"] * a.wind_align_weighted)
    out["D_ori_without_wind_alignment_141_dates"] = {
        "alignment_coefficient": float(b["wind_align_weighted"]),
        "with_term": {y: within_monitor(a, "lp_refit", y)[0] for y in POLL},
        "without_term": {y: within_monitor(a, "lp_no_alignment", y)[0] for y in POLL},
        "paper": {"vc_with_term": 0.42, "vc_without_term": 0.03}}

    # ---- E. HYSPLIT at each community monitor, 141 dates, and the share within a factor of 10
    assert a[list(HYSPLIT.values())].notna().all().all()
    paper_e = {"elementary": {"vc": 0.49, "benzene": 0.27}, "johnson_riley": {"vc": 0.68, "benzene": 0.30}}
    e = {}
    for s, g in a.groupby("site"):
        e[s] = {}
        for y in POLL:
            pred = g[HYSPLIT[y]].to_numpy(float)
            meas = g[y].clip(lower=0).to_numpy(float) / UG[y][0] * UG[y][1] / 24.45
            det = meas > 0
            ratio = pred[det] / meas[det]
            e[s][y] = {"rho": rho(g[HYSPLIT[y]], g[y]), "n": int(len(g)), "detected": int(det.sum()),
                       "within_factor_10_of_detected": float(np.mean((ratio >= 0.1) & (ratio <= 10))),
                       "paper_rho": paper_e[s][y]}
    shares = [v["within_factor_10_of_detected"] for s in e.values() for v in s.values()]
    out["E_hysplit_each_monitor_141_dates"] = {"monitors": e, "within_factor_10_range": [min(shares), max(shares)],
                                               "paper_within_factor_10_range_pct": [67, 83]}

    # ---- F. the time-shift check with every shift of 30 days or more
    panel = pd.read_parquet(W.PANEL)
    paper_f = {"diurnal_temperature_range": 0.53, "boundary_layer_height": -0.42, "wind_speed": -0.30,
               "temperature": 0.28, "solar_radiation": 0.23, "atmospheric_pressure": 0.15, "relative_humidity": -0.14,
               "precipitation": -0.10}
    out["F_time_shift_check_every_shift"] = {"shift_rule": "every shift of 30 days or more, wrapped around"}
    for city in ("pgh", "lou"):
        dd = W.daily(panel, city)
        yv, n = dd.complaints.to_numpy(), len(dd)
        shifts = np.arange(30, n - 30 + 1)
        res = {}
        for v in W.VARS:
            x = dd[v].to_numpy()
            r, p = spearmanr(x, yv)
            null = np.array([spearmanr(np.roll(x, s), yv)[0] for s in shifts])
            k = int(np.sum(np.abs(null) >= abs(r)))
            res[v] = {"rho": float(r), "p_spearman_two_sided": float(p), "shifts_at_least_as_large": k,
                      "p_shift": float((k + 1) / (len(shifts) + 1))}
        out["F_time_shift_check_every_shift"][city] = {"days": n, "shifts": int(len(shifts)), "variables": res}
    pgh = out["F_time_shift_check_every_shift"]["pgh"]["variables"]

    # ---- G. printed values whose saved three-decimal result ends in 5
    earlier = {y: within_monitor(a, "f_corrected", y)[0] for y in ("vc", "benzene", "total_voc")}
    older = {y: within_monitor(c, "f_deployed_on_era5", y, by="site_id")[0] for y in POLL}
    L.round = lambda x, n=0: x                    # local_reports_vs_ori rounds with round(); here it keeps every digit
    with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
        L.main(os.path.join(HERE, "refit_inputs", "local_reports_2026.csv"),
               os.path.join(HERE, "refit_inputs", "era5_cell_daily_2026.csv"), "2026-10-15", os.path.join(tmp, "o.json"))
        full = json.load(open(os.path.join(tmp, "o.json")))
    saved = json.load(open(os.path.join(HERE, "local_reports_vs_ori_to_1015.json")))
    for part in ("report_level", "day_level_most_reported_spot"):
        for u, v in zip(full[part], saved[part]):
            for k, x in u.items():
                if isinstance(x, float):
                    assert round(x, 4 if k.startswith("p_") else 3) == v[k], (part, k, x, v[k])
    after = full["report_level"][1]
    assert after["label"].startswith("b.") and after["odor_reports"] == 36
    out["G_values_saved_to_three_decimals_ending_in_5"] = {
        "earlier_ori_two_community_monitors_141_dates": earlier,
        "earlier_ori_older_monitors_2011_2022": older,
        "local_reports_after_training_cutoff_to_2026_10_15": {
            k: after[k] for k in ("window_days", "odor_reports", "odor_reports_on_days_over_alert_line",
                                  "share_of_odor_reports_over_line", "share_of_window_days_over_line_at_report_locations")},
        "paper": {"earlier_vc": 0.45, "earlier_total_voc": 0.50, "older_benzene": 0.31, "share_of_days_pct": 33}}

    # ---- every value still rounds to the number printed in the paper
    def same(value, printed, places=2):
        assert round(value, places) == printed, (value, printed)

    for s in RES:
        for y in POLL:
            same(out["A_ori_each_monitor_141_dates"][s][y]["rho"], paper_a[s][y])
            same(e[s][y]["rho"], paper_e[s][y])
    for y in POLL:
        r_ = out["B_ori_lwd_all_samples"][y]
        same(r_["rho"], paper_b[y][0]); assert r_["n"] == 180
        same(r_["p_spearman_two_sided"], paper_b[y][1], 2 if y == "vc" else 3)
        lo, hi = out["C_ori_older_monitors_by_period"]["range"][y]
        same(lo, out["C_ori_older_monitors_by_period"]["paper"][y][0]); same(hi, out["C_ori_older_monitors_by_period"]["paper"][y][1])
    same(out["D_ori_without_wind_alignment_141_dates"]["with_term"]["vc"], 0.42)
    same(out["D_ori_without_wind_alignment_141_dates"]["without_term"]["vc"], 0.03)
    assert [round(100 * v) for v in out["E_hysplit_each_monitor_141_dates"]["within_factor_10_range"]] == [67, 83]
    for v, printed in paper_f.items():
        same(pgh[v]["rho"], printed)
        assert pgh[v]["p_spearman_two_sided"] < 0.001 and pgh[v]["p_shift"] < 0.001, (v, pgh[v])
    same(earlier["vc"], 0.45); same(earlier["total_voc"], 0.50); same(older["benzene"], 0.31)
    same(100 * after["share_of_window_days_over_line_at_report_locations"], 33, 0)

    with open(os.path.join(HERE, "paper_numbers_saved.json"), "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))
    print("wrote paper_numbers_saved.json; every value rounds to the number printed in the paper")


if __name__ == "__main__":
    main()
