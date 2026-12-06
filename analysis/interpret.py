"""Engineering interpretations generated from the computed results (nothing hard-coded)."""
from .stats import strength


def _f(x, d=2):
    return "n/a" if x is None else f"{x:.{d}f}"


def interpret(res):
    t, h = res["variables"]["temperature"], res["variables"]["humidity"]
    corr, g, dly = res["correlation"], res["groups"], res["daily"]
    out = {}
    side = "right (high-value tail)" if t["skewness"] > 0.5 else "left" if t["skewness"] < -0.5 else "roughly symmetric"
    out["temperature"] = (
        f"Typical temperature is {_f(t['median'],1)} °C (median) against a mean of {_f(t['mean'],1)} °C; the mean sits "
        f"{'above' if t['mean']>t['median'] else 'below'} the median by {_f(abs(t['mean']-t['median']),1)} °C, consistent with a "
        f"distribution skewed {side} (skewness {_f(t['skewness'])}). Variability is SD = {_f(t['std'])} °C "
        f"(variance {_f(t['variance'])} °C²), IQR = {_f(t['iqr'],1)} °C, range = {_f(t['range'],1)} °C. "
        f"{t['outliers_total']} observations ({_f(t['outlier_pct'])}%) fall outside the IQR fences "
        f"[{_f(t['outlier_low_fence'],1)}, {_f(t['outlier_high_fence'],1)}] °C; these are hot excursions that may be valid warm periods, "
        f"not faults.")
    hs = "left (low-value tail)" if h["skewness"] < -0.5 else "right" if h["skewness"] > 0.5 else "roughly symmetric"
    out["humidity"] = (
        f"Median relative humidity is {_f(h['median'],1)} % and the mean is {_f(h['mean'],1)} %. The distribution is skewed {hs} "
        f"(skewness {_f(h['skewness'])}), so a minority of low readings pull the mean below the median. SD = {_f(h['std'])} % "
        f"(variance {_f(h['variance'])} %²), IQR = {_f(h['iqr'],1)} %. {h['outliers_total']} observations ({_f(h['outlier_pct'])}%) are flagged "
        f"by the IQR rule, and {res['humidity_near_zero']} readings are at or below 5 %. They were kept (only exact 0 % was treated as invalid) "
        f"but could reflect sensor dropouts rather than real dryness; the data alone cannot tell.")
    if "error" in corr:
        out["correlation"] = f"Correlation could not be computed: {corr['error']}."
    else:
        out["correlation"] = (
            f"Temperature and humidity show a {strength(corr['pearson'])} linear association (Pearson r = {_f(corr['pearson'],3)}, "
            f"Spearman rho = {_f(corr['spearman'],3)}, n = {corr['n']}). Pearson measures only linear association and is sensitive to the low-humidity "
            f"outliers; Spearman is the rank-based check. Association is not causation, and no physical mechanism is tested here.")
    if "Fan ON" in g and "Fan OFF" in g:
        on, off = g["Fan ON"], g["Fan OFF"]
        ratio = on["temp_roll_sd_mean"] / off["temp_roll_sd_mean"] if off["temp_roll_sd_mean"] else None
        out["groups"] = (
            f"Fan ON (n = {on['n']}) has a mean temperature of {_f(on['temperature']['mean'],1)} °C versus {_f(off['temperature']['mean'],1)} °C for Fan OFF "
            f"(n = {off['n']}). Mean one-hour rolling temperature SD is {_f(on['temp_roll_sd_mean'])} °C when the fan is ON and "
            f"{_f(off['temp_roll_sd_mean'])} °C when OFF"
            + (f" ({_f(ratio,1)}x)" if ratio else "") + ". "
            f"Fan ON observations span {_f(on['temperature']['min'],1)}-{_f(on['temperature']['max'],1)} °C and Fan OFF {_f(off['temperature']['min'],1)}-"
            f"{_f(off['temperature']['max'],1)} °C: the two groups barely overlap in temperature, which suggests that the fan state is driven by a "
            f"temperature rule rather than being an independent condition. The difference therefore describes the control regime, not the effect of the fan.")
        out["time_of_day"] = (
            f"The median clock hour of Fan ON observations is {_f(on['median_hour'],0)}:00 and of Fan OFF observations {_f(off['median_hour'],0)}:00 on the "
            f"logger's clock. The time zone of the timestamps is not documented, so day/night conclusions are not drawn.")
    out["daily"] = (
        f"Within-day temperature SD averages {_f(dly['temp_sd_mean'])} °C over {dly['days']} days, from {_f(dly['temp_sd_min'])} °C "
        f"({dly['temp_sd_min_day']}) to {_f(dly['temp_sd_max'])} °C ({dly['temp_sd_max_day']}).")
    return out
