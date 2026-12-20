"""Table S3 of the paper with unrounded values (DEVIATIONS 48, post hoc, descriptive).

paper_review_checks.json (blocks A and B) holds the values of Table S3 rounded to three decimals, and the paper prints
two. Where a saved value ends in 5 (for example -0.495) the file cannot say which way the printed value should round.
This script repeats blocks A and B of paper_review_checks.py exactly (same data, same seed 20261111, same order of
calls, so the same random draws) with the rounding inside score_refit.paired switched off, checks that its values
rounded to three decimals are the saved ones, and writes them unrounded.

Output: table_s3_unrounded.json
Run: ~/weather-varaible-analysis/.venv/bin/python table_s3_unrounded.py   (about ten minutes)
"""
import json
import os

import numpy as np
import pandas as pd

import score_refit as S

HERE = os.path.dirname(os.path.abspath(__file__))
S.round = lambda x, n=0: x                     # score_refit.paired rounds with round(); here it keeps every digit
S.rng = np.random.default_rng(20261111)
d = pd.read_csv(os.path.join(HERE, "all_dates_monitor_days.csv"))
assert d.date.nunique() == 141 and len(d) == 282
TRAP = [c for c in d.columns[20:37] if "downwind" not in c]
assert len(TRAP) == 15
d["composite"] = d.groupby("site")[TRAP].rank(pct=True).mean(axis=1)
d["ori_hd"] = d.groupby("site")[["f_refit", "hd"]].rank(pct=True).mean(axis=1)
d["composite_hd"] = d.groupby("site")[["composite", "hd"]].rank(pct=True).mean(axis=1)
out = {"A": {}, "B": {}}


def pr(y, a, b):
    r = S.paired(d, y, a, b)
    return {"a_rho": r["refit_rho"], "b_rho": r["comparator_rho"], "diff": r["diff"], "ci95": r["ci95"], "p_swap": r["p_swap"]}


for y in ["benzene", "vc"]:
    for c in TRAP + ["composite", "hd"]:
        out["A"][f"ORI minus {c} | {y}"] = pr(y, "f_refit", c)
        print(y, c, flush=True)
for y in ["vc", "benzene", "edc", "butadiene", "total_voc"]:
    out["B"][y] = pr(y, "ori_hd", "composite_hd")
    print("B", y, flush=True)

saved = json.load(open(os.path.join(HERE, "paper_review_checks.json")))
for blk in ("A", "B"):
    assert set(out[blk]) == set(saved[blk])
    for k, v in out[blk].items():
        for f in ("a_rho", "b_rho", "diff"):
            assert round(v[f], 3) == saved[blk][k][f], (blk, k, f, v[f], saved[blk][k][f])
        assert [round(x, 3) for x in v["ci95"]] == saved[blk][k]["ci95"], (blk, k, v["ci95"], saved[blk][k]["ci95"])
json.dump({"note": "DEVIATIONS 48. Blocks A and B of paper_review_checks.json, unrounded; same seed and draws.",
           "terms": TRAP, **out}, open(os.path.join(HERE, "table_s3_unrounded.json"), "w"), indent=1, default=float)
print("every value rounds to the one saved in paper_review_checks.json; wrote table_s3_unrounded.json")
