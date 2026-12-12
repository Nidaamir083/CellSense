EOL_SOH = 0.70  # end of life: 30% capacity fade


def add_soh(df, baseline_cycles=1):
    """Add an 'soh' column: capacity divided by the starting capacity."""
    out = df.copy()
    baseline = out["capacity_ah"].iloc[:baseline_cycles].mean()
    out["soh"] = out["capacity_ah"] / baseline
    return out


def end_of_life_cycle(df, threshold=EOL_SOH):
    """First discharge number where SOH drops to the threshold, or None."""
    below = df[df["soh"] <= threshold]
    if below.empty:
        return None
    return int(below["discharge_no"].iloc[0])