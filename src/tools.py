"""Tools the agent can call. All numbers come from tested code, not from the AI."""
from src.anomaly import flag_anomalies
from src.health import EOL_SOH, add_soh, end_of_life_cycle
from src.loader import discharge_table

CELLS = ["B0005", "B0006", "B0007"]


def _table(cell_id):
    if cell_id not in CELLS:
        raise ValueError(f"Unknown cell {cell_id}. Available cells: {CELLS}")
    return flag_anomalies(add_soh(discharge_table(cell_id)))


def get_soh_summary(cell_id: str) -> dict:
    """State-of-health summary for one battery cell (e.g. 'B0005'):
    starting capacity, final capacity, final SOH, and the first cycle at or
    below the 70% end-of-life threshold (None if it never gets there)."""
    df = _table(cell_id)
    return {
        "cell": cell_id,
        "discharge_cycles": len(df),
        "start_capacity_ah": round(float(df["capacity_ah"].iloc[0]), 3),
        "final_capacity_ah": round(float(df["capacity_ah"].iloc[-1]), 3),
        "final_soh_percent": round(float(df["soh"].iloc[-1]) * 100, 1),
        "end_of_life_threshold_percent": EOL_SOH * 100,
        "first_cycle_at_or_below_threshold": end_of_life_cycle(df),
        "average_fade_percent_per_100_cycles": round(
            float((1 - df["soh"].iloc[-1]) * 100 / len(df) * 100), 1),
    }


def find_anomalies(cell_id: str) -> dict:
    """Cycles of one cell (e.g. 'B0005') whose capacity, voltage or temperature
    jumped away from neighbouring cycles. Each flagged cycle says what type
    of jump it was and whether capacity went up (recovery) or down (loss)."""
    df = _table(cell_id)
    events = []
    for _, row in df[df["anomaly"]].iterrows():
        kinds = [k for k, f in [("capacity", "flag_capacity"), ("voltage", "flag_voltage"),
                                ("temperature", "flag_temp"), ("fast_fade", "flag_fade")] if row[f]]
        jump = float(row["soh_jump"]) * 100
        events.append({
            "discharge_cycle": int(row["discharge_no"]),
            "flag_types": kinds,
            "soh_percent": round(float(row["soh"]) * 100, 1),
            "soh_jump_percent_vs_neighbours": round(jump, 1),
            "capacity_direction": (
                ("recovery (capacity up)" if jump > 0 else "loss (capacity down)")
                if "capacity" in kinds else "not a capacity flag"),
        })
    return {"cell": cell_id, "flagged_count": len(events), "events": events}


def compare_cells() -> dict:
    """Compare all available cells. Returns each cell's summary and flagged events
    (cycle, flag types, direction), plus flagged cycle numbers that appear in more
    than one cell (these suggest experiment-level events, not cell faults)."""
    summaries, events = {}, {}
    for cell in CELLS:
        summaries[cell] = get_soh_summary(cell)
        events[cell] = find_anomalies(cell)["events"]
    flagged = {c: [e["discharge_cycle"] for e in ev] for c, ev in events.items()}
    shared = sorted({c for c in sum(flagged.values(), [])
                     if sum(c in v for v in flagged.values()) > 1})
    cells_by_cycle = {str(c): [cell for cell in CELLS if c in flagged[cell]] for c in shared}
    return {"summaries": summaries, "flagged_events_by_cell": events,
            "flagged_cycles": flagged, "cycles_flagged_in_more_than_one_cell": shared,
            "which_cells_flagged_each_shared_cycle": cells_by_cycle}