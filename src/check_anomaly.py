import plotly.graph_objects as go

from src.anomaly import flag_anomalies
from src.health import add_soh
from src.loader import discharge_table

for cell in ["B0005", "B0006", "B0007"]:
    df = flag_anomalies(add_soh(discharge_table(cell)))
    print(
        f"{cell}: {int(df['anomaly'].sum())} flagged "
        f"(capacity {int(df['flag_capacity'].sum())}, "
        f"voltage {int(df['flag_voltage'].sum())}, "
        f"temp {int(df['flag_temp'].sum())}, "
        f"fade {int(df['flag_fade'].sum())})"
    )
    print("  cycles:", df.loc[df["anomaly"], "discharge_no"].tolist())

df = flag_anomalies(add_soh(discharge_table("B0005")))
bad = df[df["anomaly"]]
fig = go.Figure()
fig.add_scatter(x=df["discharge_no"], y=df["soh"], mode="lines", name="SOH")
fig.add_scatter(x=bad["discharge_no"], y=bad["soh"], mode="markers",
                marker=dict(size=10, color="red"), name="flagged")
fig.update_layout(title="B0005 state of health with flagged cycles")
fig.show()