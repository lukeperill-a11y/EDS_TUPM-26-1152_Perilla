"""Stage 6: static graphs and controlled HTML animations, generated from the same analysis frame."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.animation as manim
import numpy as np
from . import config as C

matplotlib.rcParams["animation.embed_limit"] = 80
COL = {"Fan ON": "#d9822b", "Fan OFF": "#2f7d4f"}
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 9, "figure.dpi": 100})


def fig_timeseries(df, path):
    fig, ax = plt.subplots(2, 1, figsize=(9, 5.2), sharex=True)
    t = df["timestamp"]
    for a, col, lab, c in ((ax[0], "temperature_c", "Temperature (°C)", "#b5452c"),
                           (ax[1], "humidity_pct", "Relative humidity (%)", "#2c6fb5")):
        a.plot(t, df[col], lw=.6, color=c)
        lo, hi = np.nanmin(df[col]), np.nanmax(df[col])
        a.fill_between(t, lo, hi, where=df["fan_on"] == 1, color=COL["Fan ON"], alpha=.18, step="mid", linewidth=0, label="Fan ON")
        a.set_ylabel(lab)
    ax[0].legend(loc="upper left", frameon=False)
    ax[0].set_title("Q1: How do temperature and humidity vary over January 2024? (5-min grid, shaded = Fan ON)")
    ax[1].set_xlabel("Logger timestamp")
    fig.autofmt_xdate(); fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def fig_boxplot(df, path):
    fig, ax = plt.subplots(1, 2, figsize=(8, 4.2))
    order = ["Fan OFF", "Fan ON"]
    for a, col, lab in ((ax[0], "temperature_c", "Temperature (°C)"), (ax[1], "humidity_pct", "Relative humidity (%)")):
        data = [df.loc[df["fan_state"] == s, col].dropna() for s in order]
        bp = a.boxplot(data, tick_labels=[f"{s}\n(n={len(d)})" for s, d in zip(order, data)], patch_artist=True, flierprops=dict(markersize=2, alpha=.4))
        for patch, s in zip(bp["boxes"], order):
            patch.set_facecolor(COL[s]); patch.set_alpha(.6)
        a.set_ylabel(lab)
    fig.suptitle("Q2: How do spread and outliers differ between fan states? (IQR whiskers, 1.5 x IQR)")
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def fig_scatter(df, path, corr):
    fig, ax = plt.subplots(figsize=(6.4, 4.6))
    for s in ("Fan OFF", "Fan ON"):
        sub = df[df["fan_state"] == s]
        ax.scatter(sub["temperature_c"], sub["humidity_pct"], s=5, alpha=.25, color=COL[s], label=s)
    ax.set_xlabel("Temperature (°C)"); ax.set_ylabel("Relative humidity (%)")
    r = f"Pearson r = {corr['pearson']:.3f}, Spearman = {corr['spearman']:.3f}" if "pearson" in corr else "correlation unavailable"
    ax.set_title(f"Q3: Are temperature and humidity associated? ({r})", fontsize=9)
    ax.legend(markerscale=3, frameon=False); fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def fig_rollsd(df, path):
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    bins = np.linspace(0, np.nanpercentile(df["temp_roll_sd"], 99.5), 40)
    for s in ("Fan OFF", "Fan ON"):
        v = df.loc[df["fan_state"] == s, "temp_roll_sd"].dropna()
        ax.hist(v, bins=bins, alpha=.55, color=COL[s], label=f"{s} (n={len(v)})")
    ax.set_xlabel("1-hour rolling SD of temperature (°C)"); ax.set_ylabel("5-min observations")
    ax.set_title("Q4: How is short-term temperature volatility distributed?", fontsize=9)
    ax.legend(frameon=False); fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def _days(df):
    return sorted(df["date"].unique())


def anim_reveal(df, path):
    """Frame variable: day of January 2024 (cumulative reveal up to the end of that day). Axes fixed."""
    days = _days(df)
    fig, ax = plt.subplots(2, 1, figsize=(8, 4.8), sharex=True)
    t0, t1 = df["timestamp"].min(), df["timestamp"].max()
    ax[0].set_xlim(t0, t1); ax[0].set_ylim(df["temperature_c"].min() - 1, df["temperature_c"].max() + 1)
    ax[1].set_ylim(0, np.nanpercentile(df["temp_roll_sd"], 99.9) * 1.05)
    ax[0].set_ylabel("Temperature (°C)"); ax[1].set_ylabel("1-h rolling SD (°C)")
    (l1,) = ax[0].plot([], [], lw=.7, color="#b5452c"); (l2,) = ax[1].plot([], [], lw=.7, color="#2f7d4f")
    ttl = fig.suptitle("")
    fig.autofmt_xdate(); fig.tight_layout(rect=(0, 0, 1, .94))

    def upd(i):
        sub = df[df["date"] <= days[i]]
        l1.set_data(sub["timestamp"], sub["temperature_c"]); l2.set_data(sub["timestamp"], sub["temp_roll_sd"])
        ttl.set_text(f"Cumulative reveal: day {i+1} of {len(days)} (through {days[i]})")
        return l1, l2
    a = manim.FuncAnimation(fig, upd, frames=len(days), blit=False)
    open(path, "w", encoding="utf-8").write(_wrap(a.to_jshtml(fps=3, default_mode="once"), "Cumulative reveal of temperature and rolling volatility"))
    plt.close(fig)


def anim_daily_scatter(df, path):
    """Frame variable: calendar day (that day's observations only). Axes fixed for comparability."""
    days = _days(df)
    fig, ax = plt.subplots(figsize=(6.4, 4.6))
    ax.set_xlim(df["temperature_c"].min() - 1, df["temperature_c"].max() + 1)
    ax.set_ylim(0, 100); ax.set_xlabel("Temperature (°C)"); ax.set_ylabel("Relative humidity (%)")
    sc = {s: ax.scatter([], [], s=8, alpha=.5, color=COL[s], label=s) for s in ("Fan OFF", "Fan ON")}
    ax.legend(loc="lower right", frameon=False, markerscale=2)
    ttl = ax.set_title(""); fig.tight_layout()

    def upd(i):
        sub = df[df["date"] == days[i]]
        for s, c in sc.items():
            m = sub[sub["fan_state"] == s]
            c.set_offsets(np.c_[m["temperature_c"], m["humidity_pct"]] if len(m) else np.empty((0, 2)))
        ttl.set_text(f"{days[i]}  |  n = {len(sub)}  |  daily temperature SD = {np.std(sub['temperature_c'], ddof=1):.2f} °C")
        return tuple(sc.values())
    a = manim.FuncAnimation(fig, upd, frames=len(days), blit=False)
    open(path, "w", encoding="utf-8").write(_wrap(a.to_jshtml(fps=2, default_mode="once"), "Daily temperature-humidity state"))
    plt.close(fig)


GLYPHS = {"fa-fast-backward": "\u23ee", "fa-step-backward": "\u23f4", "fa-play fa-flip-horizontal": "\u25c0 Reverse",
          "fa-pause": "\u23f8 Pause", "fa-play": "\u25b6 Play", "fa-step-forward": "\u23f5",
          "fa-fast-forward": "\u23ed", "fa-minus": "\u2212", "fa-plus": "+"}


def _wrap(js_html, title):
    """Self-contained page: Matplotlib's player loads Font Awesome from a CDN, so icons are inlined as text
    (the animation then plays and is controllable fully offline)."""
    import re
    js_html = re.sub(r'<link rel="stylesheet"\s*href="https://maxcdn[^"]*">', "", js_html)
    for cls, g in sorted(GLYPHS.items(), key=lambda kv: -len(kv[0])):
        js_html = js_html.replace(f'<i class="fa {cls}"></i>', g)
    return (f"<!doctype html><html><head><meta charset='utf-8'><title>{title}</title>"
            "<style>button{font-size:15px;padding:4px 10px;margin:2px;cursor:pointer}</style></head>"
            f"<body style='margin:0;font-family:sans-serif'>{js_html}</body></html>")
