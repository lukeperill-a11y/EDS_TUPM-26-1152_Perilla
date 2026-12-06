"""Builds multi-panel figures for the paper from the cleaned data (same frames as the animations)."""
import sys; sys.path.insert(0, '.')
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from analysis import config as C
from analysis.stats import rolling_std

df = pd.read_csv(C.OUT_TABLES / "cleaned_data.csv", parse_dates=["timestamp"])
df["date"] = df["timestamp"].dt.strftime("%Y-%m-%d")
df["temp_roll_sd"] = rolling_std(df["temperature_c"].to_numpy())
days = sorted(df["date"].unique()); COL = {"Fan ON": "#d9822b", "Fan OFF": "#2f7d4f"}
plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False})

fig, ax = plt.subplots(2, 3, figsize=(7.2, 4.2), sharex="row")
for k, d in enumerate((1, 10, 31)):
    sub = df[df["date"] <= days[d - 1]]
    ax[0, k].plot(sub["timestamp"], sub["temperature_c"], lw=.5, color="#b5452c")
    ax[1, k].plot(sub["timestamp"], sub["temp_roll_sd"], lw=.5, color="#2f7d4f")
    for r in (0, 1): ax[r, k].set_xlim(df["timestamp"].min(), df["timestamp"].max())
    ax[0, k].set_ylim(df["temperature_c"].min() - 1, df["temperature_c"].max() + 1)
    ax[1, k].set_ylim(0, np.nanpercentile(df["temp_roll_sd"], 99.9) * 1.05)
    ax[0, k].set_title(f"Frame: day {d}", fontsize=8); ax[1, k].tick_params(axis="x", labelrotation=60, labelsize=6)
    ax[0, k].tick_params(labelbottom=False)
ax[0, 0].set_ylabel("Temp. (°C)"); ax[1, 0].set_ylabel("1-h rolling SD (°C)")
fig.tight_layout(); fig.savefig("paper/frames_anim1.png", dpi=200); plt.close(fig)

fig, ax = plt.subplots(1, 3, figsize=(7.2, 2.4), sharex=True, sharey=True)
for a, d in zip(ax, (3, 12, 27)):
    sub = df[df["date"] == days[d - 1]]
    for s in ("Fan OFF", "Fan ON"):
        m = sub[sub["fan_state"] == s]; a.scatter(m["temperature_c"], m["humidity_pct"], s=3, alpha=.5, color=COL[s], label=s)
    a.set_title(f"{days[d-1]} (n={len(sub)})", fontsize=7); a.set_xlabel("Temperature (°C)")
    a.set_ylim(0, 100)
ax[0].set_ylabel("Humidity (%)"); ax[0].legend(frameon=False, markerscale=2, fontsize=6, loc="lower right")
fig.tight_layout(); fig.savefig("paper/frames_anim2.png", dpi=200); plt.close(fig)

fig, ax = plt.subplots(figsize=(3.5, 4.6)); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 16)
steps = ["1 Load CSV + verify columns", "2 Standardize types, units", "3 Filter: Jan 2024 window", "4 Clean: dedup, flag, 5-min grid",
         "5 Analyze (NumPy statistics)", "6 Visualize: 4 graphs, 2 animations", "7 Present: protected Flask views", "8 Export: CSV / JSON / PNG / HTML"]
for i, s in enumerate(steps):
    y = 15 - i * 1.9
    ax.add_patch(FancyBboxPatch((.5, y - .7), 9, 1.4, boxstyle="round,pad=0.05", fc="#e3f1e6", ec="#2f7d4f"))
    ax.text(5, y, s, ha="center", va="center", fontsize=7.5)
    if i < len(steps) - 1: ax.annotate("", xy=(5, y - 1.2), xytext=(5, y - .75), arrowprops=dict(arrowstyle="->", color="#2f7d4f"))
fig.savefig("paper/pipeline.png", dpi=200, bbox_inches="tight"); plt.close(fig)
print("figures ok")
