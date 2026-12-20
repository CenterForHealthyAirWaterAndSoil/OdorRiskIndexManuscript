"""Table S2 of the paper with unrounded values (DEVIATIONS 48, post hoc, descriptive).

all_dates_refit_results.json holds the score differences of Table S2 rounded to three decimals, and the paper prints
two. Where a saved value ends in 5 (for example -0.345) the file cannot say which way the printed value should round.
This script runs score_all_dates_refit.main() as it stands (same data, same seed 20261111, same order of calls, so the
same random draws) with the rounding inside score_refit switched off and with that script's two output files caught
in memory, so all_dates_refit_results.json and ALL_DATES_REFIT_RESULTS.md are not rewritten. It checks that its values
rounded to three decimals are the saved ones and writes the paired block unrounded.

Output: table_s2_unrounded.json
Run: ~/weather-varaible-analysis/.venv/bin/python table_s2_unrounded.py   (about fifteen minutes)
"""
import builtins
import io
import json
import os
import types

import numpy as np

import score_all_dates_refit as M

HERE = os.path.dirname(os.path.abspath(__file__))
caught = {}


def keep_in_memory(path, mode="r", *a, **k):
    """score_all_dates_refit writes two files; here they go to memory and the saved files stay as they are."""
    return io.StringIO() if "w" in mode else builtins.open(path, mode, *a, **k)


M.open = keep_in_memory
M.json = types.SimpleNamespace(dump=lambda obj, f, **k: caught.update(out=obj), load=json.load)
M.S.round = lambda x, n=0: x                    # score_refit rounds with round(); here it keeps every digit
M.S.rng = np.random.default_rng(20261111)
M.main()

out = caught["out"]
saved = json.load(open(os.path.join(HERE, "all_dates_refit_results.json")))
assert set(out["paired"]) == set(saved["paired"])
for k, v in out["paired"].items():
    for f in ("a_rho", "b_rho", "diff"):
        assert round(v[f], 3) == saved["paired"][k][f], (k, f, v[f], saved["paired"][k][f])
    assert [round(x, 3) for x in v["ci95"]] == saved["paired"][k]["ci95"], (k, v["ci95"], saved["paired"][k]["ci95"])
for k, v in out["scores"].items():
    for y, r in v.items():
        assert round(r["rho"], 3) == saved["scores"][k][y]["rho"], (k, y)
json.dump({"note": "DEVIATIONS 48. The paired block of all_dates_refit_results.json, unrounded; same seed and draws.",
           "paired": out["paired"]}, open(os.path.join(HERE, "table_s2_unrounded.json"), "w"), indent=1, default=float)
print("every value rounds to the one saved in all_dates_refit_results.json; wrote table_s2_unrounded.json")
