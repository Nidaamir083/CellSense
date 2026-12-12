from src.health import add_soh, end_of_life_cycle
from src.loader import discharge_table

for cell in ["B0005", "B0006", "B0007"]:
    df = add_soh(discharge_table(cell))
    print(
        f"{cell}: {len(df)} cycles, "
        f"start {df['capacity_ah'].iloc[0]:.3f} Ah, "
        f"final SOH {df['soh'].iloc[-1]:.1%}, "
        f"reaches 70% at cycle {end_of_life_cycle(df)}"
    )