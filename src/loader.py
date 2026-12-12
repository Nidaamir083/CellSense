from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
PROCESSED_DIR = ROOT / "processed"


def load_cycles(cell_id, data_dir=DATA_DIR):
    """Read the raw cycle records for one cell, e.g. 'B0005'."""
    from scipy.io import loadmat

    path = Path(data_dir) / f"{cell_id}.mat"
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Put the .mat files in the data folder.")
    mat = loadmat(path, squeeze_me=True, struct_as_record=False)
    return mat[cell_id].cycle


def _table_from_mat(cell_id, data_dir):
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
            "cycle_index": index,
            "discharge_no": n,
            "capacity_ah": float(np.squeeze(d.Capacity)),
            "duration_s": float(time[-1] - time[0]),
            "start_voltage": float(volts[0]),
            "min_voltage": float(volts.min()),
            "mean_temp_c": float(temp.mean()),
            "max_temp_c": float(temp.max()),
        })
    return pd.DataFrame(rows)


def discharge_table(cell_id, data_dir=DATA_DIR):
    """One row per discharge cycle. Uses the raw .mat file if present; otherwise
    uses the small processed CSV that is stored in the repo (for the deployed app)."""
    mat_path = Path(data_dir) / f"{cell_id}.mat"
    csv_path = PROCESSED_DIR / f"{cell_id}_discharge.csv"
    if mat_path.exists():
        return _table_from_mat(cell_id, data_dir)
    if csv_path.exists():
        return pd.read_csv(csv_path)
    raise FileNotFoundError(
        f"No data for {cell_id}. Put {cell_id}.mat in data/ or provide {csv_path}.")