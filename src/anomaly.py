import numpy as np
import pandas as pd


def _neighbour_residual(series, half=5):
    """Value minus the median of its neighbours (the point itself is excluded).
    Leaves only sudden jumps and removes the slow trend."""
    values = series.to_numpy(dtype=float)
    out = np.zeros(len(values))
    for i in range(len(values)):
        lo, hi = max(0, i - half), min(len(values), i + half + 1)
        neighbours = np.delete(values[lo:hi], i - lo)
        out[i] = values[i] - np.median(neighbours) if len(neighbours) else 0.0
    return pd.Series(out, index=series.index)


def _robust_z(series):
    centre = series.median()
    scale = 1.4826 * (series - centre).abs().median()
    if scale == 0 or pd.isna(scale):
        return series * 0.0
    return (series - centre) / scale


def flag_anomalies(df, z_threshold=5.0, half=5, fade_span=10,
                   min_soh_jump=0.01, min_volt_jump=0.05, min_temp_jump=1.0):
    """Flag cycles that jump away from their neighbours. A cycle is flagged only
    if it is both statistically unusual (robust z-score) and big enough to matter
    (minimum absolute size), which avoids flagging ordinary noise."""
    out = df.copy()
    soh_res = _neighbour_residual(out["soh"], half)
    volt_res = _neighbour_residual(out["min_voltage"], half)
    temp_res = _neighbour_residual(out["mean_temp_c"], half)
    out["soh_jump"] = soh_res
    out["soh_dev_z"] = _robust_z(soh_res)
    out["voltage_dev_z"] = _robust_z(volt_res)
    out["temp_dev_z"] = _robust_z(temp_res)
    out["fade_rate"] = out["soh"].diff(fade_span) / fade_span
    out["fade_z"] = _robust_z(out["fade_rate"])

    out["flag_capacity"] = (out["soh_dev_z"].abs() > z_threshold) & (soh_res.abs() > min_soh_jump)
    out["flag_voltage"] = (out["voltage_dev_z"].abs() > z_threshold) & (volt_res.abs() > min_volt_jump)
    out["flag_temp"] = (out["temp_dev_z"].abs() > z_threshold) & (temp_res.abs() > min_temp_jump)
    out["flag_fade"] = out["fade_z"] < -z_threshold
    flags = ["flag_capacity", "flag_voltage", "flag_temp", "flag_fade"]
    out["anomaly"] = out[flags].any(axis=1)
    return out