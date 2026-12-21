"""Bootstrap 95% confidence interval for each score's own within-monitor Spearman rho (for the error bars on the
which-score figure; co-author request, December 2026).

Same sample and resampling as score_all_dates_refit.py / score_refit.paired(): the 141 dates on which both community
monitors have valid vinyl chloride and benzene (282 monitor-days); dates are resampled with replacement, the same
dates at both monitors; the statistic is the mean of the two monitors' Spearman rho; the interval is the 2.5th to
97.5th percentile of 10,000 resamples. Seed 20261217. Scores are ranked once on the full sample, as in paired().
The point estimates are checked against all_dates_refit_results.json before anything is written.

Output: all_dates_refit_score_ci.json
"""
import json
import os

import numpy as np
import pandas as pd
from scipy.stats import rankdata, spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
RES = ["elementary", "johnson_riley"]
HYS = {"vc": "p_vinyl_chloride", "benzene": "p_benzene", "edc": "p_edc", "butadiene": "p_butadiene", "total_voc": "pred_sum7"}
ALL = ["vc", "edc", "benzene", "butadiene", "total_voc"]
B = 10000
SEED = 20261217


def boot_ci(d, col, y, rng):
    d = d[d.site.isin(RES)].dropna(subset=[y, col])
    both = d.groupby("date").site.nunique()
    d = d[d.date.isin(both[both == 2].index)].sort_values(["site", "date"])
    dates = np.sort(d.date.unique())
    A, Y = {}, {}
    for s in RES:
        g = d[d.site == s].set_index("date").loc[dates]
        A[s], Y[s] = rankdata(g[col]) / len(g), g[y].to_numpy(float)
    obs = float(np.mean([spearmanr(A[s], Y[s])[0] for s in RES]))
    n = len(dates)
    vals = np.full(B, np.nan)
    for i in range(B):
        idx = rng.integers(0, n, n)
        if all(np.unique(Y[s][idx]).size > 1 for s in RES):
            vals[i] = np.mean([spearmanr(A[s][idx], Y[s][idx])[0] for s in RES])
    return {"rho": obs, "ci95": [float(np.nanpercentile(vals, 2.5)), float(np.nanpercentile(vals, 97.5))],
            "dates": int(n), "resamples_used": int(np.isfinite(vals).sum())}


def main():
    s = pd.read_csv(os.path.join(HERE, "all_dates_monitor_days.csv"))
    assert s.date.nunique() == 141 and len(s) == 282
    s["combo"] = s.groupby("site")[["f_refit", "hd"]].rank(pct=True).mean(axis=1)   # as score_all_dates_refit.py
    ref = json.load(open(os.path.join(HERE, "all_dates_refit_results.json")))["exact_rho"]
    rng = np.random.default_rng(SEED)
    out = {"sample": "141 dates, 282 community monitor-days", "seed": SEED, "resamples": B,
           "method": "date bootstrap (same dates at both monitors), percentile interval, mean within-monitor Spearman rho",
           "ci": {}}
    for y in ALL:
        out["ci"][y] = {}
        for col in ["f_refit", HYS[y], "hd", "combo"]:
            r = boot_ci(s, col, y, rng)
            assert abs(r["rho"] - ref[y][col]) < 1e-9, (y, col, r["rho"], ref[y][col])
            out["ci"][y][col] = r
            print(f"{y:10s} {col:18s} {r['rho']:.3f}  [{r['ci95'][0]:.3f}, {r['ci95'][1]:.3f}]", flush=True)
    json.dump(out, open(os.path.join(HERE, "all_dates_refit_score_ci.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
