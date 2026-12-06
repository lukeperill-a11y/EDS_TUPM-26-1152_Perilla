"""Stages 3-4: filter and clean."""
import numpy as np
import pandas as pd
from . import config as C
from .loader import PipelineError


def filter_subset(df):
    """Approved unique filter: valid timestamp AND inside the study window."""
    log = {"rows_before_filter": int(len(df))}
    d = df.dropna(subset=["timestamp"])
    log["excluded_invalid_timestamp"] = int(len(df) - len(d))
    mask = (d["timestamp"] >= C.FILTER_START) & (d["timestamp"] <= C.FILTER_END)
    out = d.loc[mask].copy()
    log["excluded_outside_window"] = int(len(d) - len(out))
    log["rows_after_filter"] = int(len(out))
    if out.empty:
        raise PipelineError("The approved filter retained no observations (empty subset).")
    return out, log


def clean(df):
    """Duplicates, invalid-value flags, regularisation to a 5-minute grid.

    Rules (documented on the Methodology page):
      * exact duplicate records are dropped;
      * humidity == 0 % is flagged invalid and set to NaN (never imputed);
      * temperature/humidity are NOT imputed; statistics use available values;
      * the log has irregular bursts, so readings are aggregated by the MEDIAN
        within each 5-minute bin (fan state = majority within the bin).
    The original file is never modified.
    """
    log = {}
    d = df.sort_values("timestamp").copy()
    cols = ["timestamp", "temperature_c", "humidity_pct", "Fan_actuator_ON", "Fan_actuator_OFF"]
    before = len(d)
    d = d.drop_duplicates(subset=cols)
    log["exact_duplicates_removed"] = int(before - len(d))
    log["same_timestamp_extra_readings"] = int(d["timestamp"].duplicated().sum())

    log["missing_temperature"] = int(d["temperature_c"].isna().sum())
    log["missing_humidity_before_flagging"] = int(d["humidity_pct"].isna().sum())
    zero = d["humidity_pct"] == 0
    log["invalid_humidity_zero_flagged"] = int(zero.sum())
    d.loc[zero, "humidity_pct"] = np.nan
    over = (d["humidity_pct"] < 0) | (d["humidity_pct"] > 100)
    log["invalid_humidity_out_of_range"] = int(over.sum())
    d.loc[over, "humidity_pct"] = np.nan
    log["k_above_documented_max_in_subset"] = int((d["K"] > C.K_MAX_VALID).sum())  # reported only
    log["rows_after_dedup"] = int(len(d))

    d["bin"] = d["timestamp"].dt.floor(C.GRID)
    g = d.groupby("bin")
    reg = pd.DataFrame({
        "temperature_c": g["temperature_c"].median(),
        "humidity_pct": g["humidity_pct"].median(),
        "fan_on": (g["Fan_actuator_ON"].mean() >= 0.5).astype(int),
        "readings_in_bin": g.size(),
    })
    reg = reg.dropna(subset=["temperature_c"])
    log["bins_with_multiple_readings"] = int((reg["readings_in_bin"] > 1).sum())
    full = pd.date_range(reg.index.min().floor("D"), reg.index.max().ceil("D") - pd.Timedelta(minutes=5), freq=C.GRID)
    log["expected_5min_bins"] = int(len(full))
    log["observed_5min_bins"] = int(len(reg))
    log["empty_5min_bins"] = int(len(full) - len(reg))
    reg.index.name = "timestamp"
    reg = reg.reset_index()
    reg["fan_state"] = np.where(reg["fan_on"] == 1, "Fan ON", "Fan OFF")
    reg["date"] = reg["timestamp"].dt.strftime("%Y-%m-%d")
    reg["hour"] = reg["timestamp"].dt.hour
    log["final_rows"] = int(len(reg))
    log["final_missing_humidity"] = int(reg["humidity_pct"].isna().sum())
    if len(reg) < C.MIN_N:
        raise PipelineError(f"Insufficient data after cleaning ({len(reg)} rows).")
    return reg, log
