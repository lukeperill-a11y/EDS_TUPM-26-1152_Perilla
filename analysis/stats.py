"""Stage 5: statistics (NumPy). Sample conventions: ddof=1; skewness g1 = m3 / m2^1.5."""
import numpy as np
import pandas as pd
from . import config as C


def _clean(x):
    a = np.asarray(x, dtype=float)
    return a[np.isfinite(a)]


def describe(x):
    a = _clean(x)
    n = int(a.size)
    if n < C.MIN_N:
        return {"n": n, "error": f"insufficient data (n={n} < {C.MIN_N})"}
    q1, q3 = np.percentile(a, [25, 75])
    sd = float(np.std(a, ddof=C.DDOF))
    m = a.mean()
    m2 = np.mean((a - m) ** 2)
    skew = float(np.mean((a - m) ** 3) / m2 ** 1.5) if m2 > 0 else None
    iqr = float(q3 - q1)
    lo, hi = q1 - C.IQR_K * iqr, q3 + C.IQR_K * iqr
    n_low, n_high = int((a < lo).sum()), int((a > hi).sum())
    return {
        "n": n, "mean": float(m), "median": float(np.median(a)), "std": sd,
        "variance": float(np.var(a, ddof=C.DDOF)), "min": float(a.min()), "max": float(a.max()),
        "range": float(a.max() - a.min()), "q1": float(q1), "q3": float(q3), "iqr": iqr,
        "skewness": skew, "outlier_low_fence": float(lo), "outlier_high_fence": float(hi),
        "outliers_low": n_low, "outliers_high": n_high, "outliers_total": n_low + n_high,
        "outlier_pct": float(100 * (n_low + n_high) / n),
    }


def _rank(a):
    return pd.Series(a).rank(method="average").to_numpy()


def correlation(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    n = int(x.size)
    if n < C.MIN_N:
        return {"n": n, "error": f"insufficient paired data (n={n})"}
    if np.std(x) == 0 or np.std(y) == 0:
        return {"n": n, "error": "a variable is constant; correlation undefined"}
    return {"n": n, "pearson": float(np.corrcoef(x, y)[0, 1]),
            "spearman": float(np.corrcoef(_rank(x), _rank(y))[0, 1])}


def rolling_std(x, window=None):
    """Rolling sample SD on a regular grid; windows containing any NaN give NaN."""
    window = window or C.ROLL_WINDOW
    a = np.asarray(x, float)
    out = np.full(a.shape, np.nan)
    if a.size < window:
        return out
    w = np.lib.stride_tricks.sliding_window_view(a, window)
    ok = np.isfinite(w).all(axis=1)
    sd = np.full(w.shape[0], np.nan)
    sd[ok] = np.std(w[ok], axis=1, ddof=C.DDOF)
    out[window - 1:] = sd
    return out


def strength(r):
    r = abs(r)
    return "very weak" if r < .2 else "weak" if r < .4 else "moderate" if r < .6 else "strong" if r < .8 else "very strong"


def analyze(df):
    res = {"variables": {}, "groups": {}, "ddof": C.DDOF}
    df = df.copy()
    df["temp_roll_sd"] = rolling_std(df["temperature_c"].to_numpy())
    df["hum_roll_sd"] = rolling_std(df["humidity_pct"].to_numpy())
    for col, key in (("temperature_c", "temperature"), ("humidity_pct", "humidity")):
        res["variables"][key] = describe(df[col])
    res["correlation"] = correlation(df["temperature_c"], df["humidity_pct"])
    for state, sub in df.groupby("fan_state"):
        res["groups"][state] = {
            "n": int(len(sub)),
            "temperature": describe(sub["temperature_c"]),
            "humidity": describe(sub["humidity_pct"]),
            "temp_roll_sd_mean": float(np.nanmean(sub["temp_roll_sd"])) if sub["temp_roll_sd"].notna().any() else None,
            "hum_roll_sd_mean": float(np.nanmean(sub["hum_roll_sd"])) if sub["hum_roll_sd"].notna().any() else None,
            "corr": correlation(sub["temperature_c"], sub["humidity_pct"]),
            "median_hour": float(np.median(sub["hour"])),
        }
    daily = df.groupby("date").agg(t_sd=("temperature_c", lambda s: np.std(s, ddof=1) if s.count() > 1 else np.nan),
                                   h_sd=("humidity_pct", lambda s: np.std(s.dropna(), ddof=1) if s.count() > 1 else np.nan),
                                   t_range=("temperature_c", lambda s: s.max() - s.min()),
                                   n=("temperature_c", "size")).reset_index()
    res["daily"] = {"days": int(len(daily)),
                    "temp_sd_mean": float(np.nanmean(daily["t_sd"])),
                    "temp_sd_max": float(np.nanmax(daily["t_sd"])),
                    "temp_sd_max_day": str(daily.loc[daily["t_sd"].idxmax(), "date"]),
                    "temp_sd_min": float(np.nanmin(daily["t_sd"])),
                    "temp_sd_min_day": str(daily.loc[daily["t_sd"].idxmin(), "date"]),
                    "hum_sd_mean": float(np.nanmean(daily["h_sd"]))}
    res["humidity_near_zero"] = int((df["humidity_pct"] <= 5).sum())
    res["roll_sd"] = {"temperature": describe(df["temp_roll_sd"]), "humidity": describe(df["hum_roll_sd"])}
    return res, df, daily
