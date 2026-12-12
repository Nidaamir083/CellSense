import numpy as np
import pandas as pd

from src.anomaly import flag_anomalies


def test_injected_capacity_drop_is_flagged():
    rng = np.random.default_rng(0)
    n = 100
    df = pd.DataFrame({
        "discharge_no": range(1, n + 1),
        "soh": np.linspace(1.0, 0.8, n) + rng.normal(0, 0.001, n),
        "min_voltage": 2.75 + rng.normal(0, 0.005, n),
        "mean_temp_c": 32.0 + rng.normal(0, 0.1, n),
    })
    df.loc[50, "soh"] -= 0.05  # injected fault
    out = flag_anomalies(df)
    assert out.loc[50, "flag_capacity"]
    assert out["flag_capacity"].sum() <= 3