from pathlib import Path

import numpy as np
import pandas as pd
from scipy.io import loadmat

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_cycles(cell_id, data_dir=DATA_DIR):
    """Read the raw cycle records for one cell, e.g. 'B0005'."""
    path = Path(data_dir) / f"{cell_id}.mat"
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Put the .mat files in the data folder.")
    mat = loadmat(path, squeeze_me=True, struct_as_record=False)
    return mat[cell_id].cycle


def discharge_table(cell_id, data_dir=DATA_DIR):
    """One row per discharge cycle with capacity and simple curve features."""
    cycles = load_cycles(cell_id, data_dir)
    rows = []
    n = 0
    for index, cyc in enumerate(cycles):
        if cyc.type != "discharge":
            continue
        n += 1
        d = cyc.data
        volts = np.atleast_1d(d.Voltage_measured)
        temp = np.atleast_1d(d.Temperature_measured)
        time = np.atleast_1d(d.Time)
        rows.append({
            "cell": cell_id,
            "cycle_index": index,       # position in the raw file
            "discharge_no": n,          # 1, 2, 3 ... discharge count
            "capacity_ah": float(np.squeeze(d.Capacity)),
            "duration_s": float(time[-1] - time[0]),
            "start_voltage": float(volts[0]),
            "min_voltage": float(volts.min()),
            "mean_temp_c": float(temp.mean()),
            "max_temp_c": float(temp.max()),
        })
    return pd.DataFrame(rows)