import plotly.express as px

from src.loader import discharge_table

df = discharge_table("B0005")
print(df.head())
print(f"\nDischarge cycles: {len(df)}")
print(f"First capacity: {df['capacity_ah'].iloc[0]:.3f} Ah")
print(f"Last capacity:  {df['capacity_ah'].iloc[-1]:.3f} Ah")

fig = px.line(df, x="discharge_no", y="capacity_ah", title="B0005 capacity per discharge")
fig.show()