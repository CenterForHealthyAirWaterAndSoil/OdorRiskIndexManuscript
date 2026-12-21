"""Figure for the local Smell MyCity reports against the ORI (DEVIATIONS 46; descriptive).

The daily ORI at the most-reported location over the days after the training cutoff, with the alert line, the days
that location filed an odor report (rated 2 to 5), and the weeks the online ads ran. Same inputs, model and location
as local_reports_vs_ori.py, whose day-level numbers this draws (report days over the line against other days).

Run: python local_reports_vs_ori_figure.py <reports.csv> <era5_cell_daily_2026.csv> <window_end YYYY-MM-DD> <out_stem>
Writes <out_stem>.png (300 dpi), <out_stem>.pdf and <out_stem>_data.csv.
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

import local_reports_vs_ori as L
import score_refit as S

BLUE, INK, INK2, GRID, AXIS, SHADE = "#0072B2", "#1A1A1A", "#4D4D4D", "#E6E6E6", "#BDBDBD", "#EDEDED"
CUTOFF, AD_START, AD_END = "2026-06-06", "2026-07-31", "2026-08-31"


def main(rep_path, era5_path, end, stem):
    fits, t0, const, _ = S.load_refit()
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
    lat, lon = odor[odor.spot == top][["latitude", "longitude"]].median()
    after = cd[cd.date >= CUTOFF]
    p = L.prob_series(after, lat, lon, b, t0, const)
    n_rep = odor[odor.spot == top].groupby("date").size().reindex(p.index).fillna(0).astype(int)
    d = pd.DataFrame({"date": p.index, "ori_probability": p.to_numpy().round(5),
                      "over_alert_line": (p > L.ALERT).to_numpy(),
                      "odor_reports_from_most_reported_location": n_rep.to_numpy(),
                      "ad_campaign": (p.index >= AD_START) & (p.index <= AD_END)})
    rd = d[d.odor_reports_from_most_reported_location > 0]
    print(f"{len(d)} days {d.date.min()} to {d.date.max()}; report days {len(rd)}, over the line {int(rd.over_alert_line.sum())}; "
          f"other days {len(d) - len(rd)}, over the line {int(d.over_alert_line.sum() - rd.over_alert_line.sum())}")

    plt.rcParams.update({"font.family": ["Arial", "Helvetica", "DejaVu Sans"], "font.size": 9, "axes.labelsize": 9,
                         "text.color": INK, "axes.labelcolor": INK2, "axes.edgecolor": AXIS, "axes.linewidth": 0.8,
                         "xtick.color": INK2, "ytick.color": INK2, "xtick.labelsize": 8, "ytick.labelsize": 8,
                         "legend.fontsize": 8, "legend.frameon": False, "pdf.fonttype": 42, "ps.fonttype": 42,
                         "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white"})
    x = pd.to_datetime(d.date)
    fig, ax = plt.subplots(figsize=(7.2, 3.1))
    ax.axvspan(pd.Timestamp(AD_START), pd.Timestamp(AD_END) + pd.Timedelta(days=1), color=SHADE, lw=0,
               label="Online ads inviting reports", zorder=0)
    ax.plot(x, d.ori_probability * 100, color=BLUE, lw=1.2, label="ORI", zorder=2)
    ax.axhline(L.ALERT * 100, color=INK, lw=1.0, ls=(0, (5, 3)), label="Alert line (14.8%)", zorder=1)
    ax.scatter(pd.to_datetime(rd.date), rd.ori_probability * 100, s=30, facecolor="white", edgecolor=INK, linewidth=1.1,
               label="Day with an odor report", zorder=3)
    ax.set_ylabel("ORI (modeled chance of an odor event, %)")
    ax.set_ylim(0, None)
    ax.set_xlim(x.min() - pd.Timedelta(days=1), x.max() + pd.Timedelta(days=1))
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %-d"))
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    h, lab = ax.get_legend_handles_labels()
    order = [lab.index(k) for k in ("ORI", "Alert line (14.8%)", "Day with an odor report", "Online ads inviting reports")]
    ax.legend([h[i] for i in order], [lab[i] for i in order], loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4,
              handlelength=1.8, columnspacing=1.4, borderaxespad=0.3)
    fig.savefig(stem + ".png", dpi=300, bbox_inches="tight")
    fig.savefig(stem + ".pdf", bbox_inches="tight")
    d.to_csv(stem + "_data.csv", index=False)
    plt.close(fig)
    print("saved", stem)


if __name__ == "__main__":
    main(*sys.argv[1:5])
