"""Sensitivity checks for the paper: rolling-window length and treatment of near-zero humidity."""
import sys, json; sys.path.insert(0, '.')
import numpy as np, pandas as pd
from analysis import config as C
from analysis.stats import rolling_std, describe

df = pd.read_csv(C.OUT_TABLES / "cleaned_data.csv", parse_dates=["timestamp"])
out = {"window": [], "humidity": []}
for w in (6, 12, 24):
    sd = rolling_std(df["temperature_c"].to_numpy(), w)
    row = {"window_min": w * 5}
    for s in ("Fan OFF", "Fan ON"):
        row[s] = float(np.nanmean(sd[(df["fan_state"] == s).to_numpy()]))
    row["ratio"] = row["Fan ON"] / row["Fan OFF"]
    out["window"].append(row)
h = df["humidity_pct"]
for label, x in (("All valid (as reported)", h), ("Excluding values <= 5 %", h.where(h > 5))):
    d = describe(x)
    out["humidity"].append({"label": label, "n": d["n"], "mean": d["mean"], "median": d["median"], "std": d["std"],
                            "skewness": d["skewness"], "outlier_pct": d["outlier_pct"]})
json.dump(out, open("paper/sensitivity.json", "w"), indent=1)
print(json.dumps(out, indent=1))
