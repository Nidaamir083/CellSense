"""Fault-injection test: add a known capacity dip to a real cell and check
whether the detector finds it. Results are for SYNTHETIC faults on real data."""
import numpy as np
import pandas as pd

from src.anomaly import flag_anomalies


def run_trials(df, dip, trials=30, seed=0):
    rng = np.random.default_rng(seed)
    base = flag_anomalies(df)
    base_flags = set(base["discharge_no"][base["flag_capacity"]])
    hits, extra = 0, 0
    for _ in range(trials):
        pos = int(rng.integers(15, len(df) - 15))
        test = df.copy()
        test.loc[test.index[pos], "soh"] -= dip
        out = flag_anomalies(test)
        flagged = set(out["discharge_no"][out["flag_capacity"]])
        target = int(test["discharge_no"].iloc[pos])
        hits += target in flagged
        extra += len(flagged - base_flags - {target})
    return hits / trials, extra / trials


if __name__ == "__main__":
    from src.health import add_soh
    from src.loader import discharge_table

    rows = []
    for cell in ["B0005", "B0006", "B0007"]:
        df = add_soh(discharge_table(cell))
        for dip in [0.01, 0.02, 0.03, 0.05]:
            rate, extra = run_trials(df, dip)
            rows.append({"cell": cell, "dip_soh": dip,
                         "detection_rate": f"{rate:.0%}",
                         "new_false_flags_per_run": round(extra, 2)})
    print(pd.DataFrame(rows).to_string(index=False))