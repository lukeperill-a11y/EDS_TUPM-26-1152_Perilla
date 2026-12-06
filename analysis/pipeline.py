"""Stages 1-8 orchestration. No Flask or authentication code here."""
import json
import time
from datetime import datetime
import pandas as pd
from . import config as C
from .loader import load_raw, standardize, PipelineError
from .cleaner import filter_subset, clean
from .stats import analyze
from .interpret import interpret
from . import visuals as V

FILES = {
    "static": ["fig1_timeseries.png", "fig2_boxplot.png", "fig3_scatter.png", "fig4_rolling_sd_hist.png"],
    "animations": ["anim1_cumulative_reveal.html", "anim2_daily_scatter.html"],
}


def run_pipeline():
    timings, t_all = {}, time.perf_counter()

    def timed(name, fn, *a):
        t = time.perf_counter(); r = fn(*a); timings[name] = round(time.perf_counter() - t, 3); return r

    for d in (C.OUT_STATIC, C.OUT_ANIM, C.OUT_TABLES):
        d.mkdir(parents=True, exist_ok=True)
    raw = timed("1_load", load_raw)
    std, log_std = timed("2_standardize", standardize, raw)
    sub, log_f = timed("3_filter", filter_subset, std)
    cln, log_c = timed("4_clean", clean, sub)
    res, frame, daily = timed("5_analyze", analyze, cln)
    text = interpret(res)

    def visualize():
        V.fig_timeseries(frame, C.OUT_STATIC / FILES["static"][0])
        V.fig_boxplot(frame, C.OUT_STATIC / FILES["static"][1])
        V.fig_scatter(frame, C.OUT_STATIC / FILES["static"][2], res["correlation"])
        V.fig_rollsd(frame, C.OUT_STATIC / FILES["static"][3])
        V.anim_reveal(frame, C.OUT_ANIM / FILES["animations"][0])
        V.anim_daily_scatter(frame, C.OUT_ANIM / FILES["animations"][1])
    timed("6_visualize", visualize)

    def export():
        frame.drop(columns=["date"]).to_csv(C.OUT_TABLES / "cleaned_data.csv", index=False)
        rows = []
        for name, v in [("All", res["variables"])] + [(k, {"temperature": g["temperature"], "humidity": g["humidity"]}) for k, g in res["groups"].items()]:
            for var, s in v.items():
                rows.append({"group": name, "variable": var, **{k: x for k, x in s.items()}})
        pd.DataFrame(rows).to_csv(C.OUT_TABLES / "descriptive_statistics.csv", index=False)
        daily.to_csv(C.OUT_TABLES / "daily_volatility.csv", index=False)
    timed("8_export", export)

    timings["total_seconds"] = round(time.perf_counter() - t_all, 3)
    out = {
        "meta": {"topic_id": C.TOPIC_ID, "title": C.TITLE, "dataset_url": C.DATASET_URL, "license": C.DATASET_LICENSE,
                 "credit": C.DATASET_CREDIT, "filter": f"{C.FILTER_START} to {C.FILTER_END}",
                 "grid": C.GRID, "roll_window_min": C.ROLL_WINDOW * 5, "generated_at": datetime.now().isoformat(timespec="seconds"),
                 "raw_rows": log_std["raw_rows"]},
        "cleaning": {**log_std, **log_f, **log_c},
        "results": res, "interpretation": text, "timings": timings,
        "preview": frame.head(10)[["timestamp", "temperature_c", "humidity_pct", "fan_on", "readings_in_bin", "fan_state", "hour"]].astype(object).astype(str).to_dict(orient="records"),
    }
    (C.OUT_TABLES / "results.json").write_text(json.dumps(out, indent=1, default=str, allow_nan=False), encoding="utf-8")
    (C.OUT_TABLES / "cleaning_summary.json").write_text(json.dumps(out["cleaning"], indent=1, default=str, allow_nan=False), encoding="utf-8")
    return out


def load_cached():
    p = C.OUT_TABLES / "results.json"
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
