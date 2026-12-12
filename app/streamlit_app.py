import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.agent import investigate
from src.anomaly import flag_anomalies
from src.health import EOL_SOH, add_soh, end_of_life_cycle
from src.loader import discharge_table
from src.tools import CELLS

st.set_page_config(page_title="Battery Health Investigation Agent", layout="wide")


@st.cache_data
def load_cell(cell_id):
    return flag_anomalies(add_soh(discharge_table(cell_id)))


st.title("Battery Health Investigation Agent")
st.caption(
    "Decision-support prototype for drone and mobile-robot battery packs. "
    "Built on NASA lab battery aging data. Not a certified battery management system."
)

cell = st.sidebar.selectbox("Battery cell", CELLS)
st.sidebar.markdown(
    "**How it works**\n\n"
    "1. Code computes state of health and flags unusual cycles.\n"
    "2. The AI agent calls those tools and explains the results.\n"
    "3. A human engineer reviews and records the decision."
)
df = load_cell(cell)
eol = end_of_life_cycle(df)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Discharge cycles", len(df))
c2.metric("Start capacity", f"{df['capacity_ah'].iloc[0]:.3f} Ah")
c3.metric("Final SOH", f"{df['soh'].iloc[-1]:.1%}")
c4.metric("First cycle at or below 70%", eol if eol is not None else "never")

tab_health, tab_agent, tab_compare, tab_proof = st.tabs(
    ["Health and anomalies", "Agent investigation", "Compare cells", "Validation"]
)

with tab_health:
    fig = go.Figure()
    fig.add_scatter(x=df["discharge_no"], y=df["soh"], mode="lines", name="State of health")
    fig.add_hline(y=EOL_SOH, line_dash="dash", annotation_text="70% end-of-life threshold")
    flagged = df[df["anomaly"]]
    up = flagged[flagged["soh_jump"] > 0]
    down = flagged[flagged["soh_jump"] <= 0]
    fig.add_scatter(x=up["discharge_no"], y=up["soh"], mode="markers",
                    marker=dict(size=11, color="orange"), name="flagged: capacity recovery")
    fig.add_scatter(x=down["discharge_no"], y=down["soh"], mode="markers",
                    marker=dict(size=11, color="red"), name="flagged: capacity loss")
    fig.update_layout(xaxis_title="Discharge cycle", yaxis_title="SOH", height=450,
                      legend=dict(orientation="h", y=-0.2))
    st.plotly_chart(fig, width="stretch")
    if flagged.empty:
        st.info("No cycles flagged for this cell.")
    else:
        table = flagged[["discharge_no", "soh", "soh_jump", "flag_capacity", "flag_voltage",
                         "flag_temp", "flag_fade"]].copy()
        table["soh"] = (table["soh"] * 100).round(1)
        table["soh_jump"] = (table["soh_jump"] * 100).round(1)
        table.columns = ["Cycle", "SOH %", "Jump vs neighbours %", "Capacity", "Voltage",
                         "Temperature", "Fast fade"]
        st.dataframe(table, hide_index=True, width="stretch")

with tab_agent:
    st.write("The agent calls the analysis tools, then explains what it found. "
             "All numbers come from code, and causes are hypotheses.")
    if st.button(f"Investigate {cell}", type="primary"):
        with st.spinner("Agent is investigating..."):
            try:
                text, used = investigate(
                    f"Investigate the health of battery {cell} and tell me what an engineer should look at.",
                    cell_id=cell,
                )
                st.session_state[f"report_{cell}"] = (text, used)
            except Exception as exc:
                st.error(f"The agent could not run: {exc}")
    if f"report_{cell}" in st.session_state:
        text, used = st.session_state[f"report_{cell}"]
        st.markdown(text)
        with st.expander("Tools the agent called"):
            st.write(used or "none")

        st.subheader("Engineer decision")
        st.caption("The agent only recommends. A person decides and the decision is logged.")
        with st.form(f"decision_{cell}"):
            decision = st.radio("Decision", ["Keep in service", "Schedule inspection",
                                             "Take out of service for review"])
            note = st.text_input("Note (optional)")
            if st.form_submit_button("Record decision"):
                log = st.session_state.setdefault("decision_log", [])
                log.append({"time": datetime.now().strftime("%Y-%m-%d %H:%M"),
                            "cell": cell, "decision": decision, "note": note})
                st.success("Decision recorded.")
    log = st.session_state.get("decision_log", [])
    if log:
        st.subheader("Decision log")
        log_df = pd.DataFrame(log)
        st.dataframe(log_df, hide_index=True, width="stretch")
        st.download_button("Download log (CSV)", log_df.to_csv(index=False), "decision_log.csv")

with tab_compare:
    fig2 = go.Figure()
    for c in CELLS:
        d = load_cell(c)
        fig2.add_scatter(x=d["discharge_no"], y=d["soh"], mode="lines", name=c)
    fig2.add_hline(y=EOL_SOH, line_dash="dash")
    fig2.update_layout(xaxis_title="Discharge cycle", yaxis_title="SOH", height=450)
    st.plotly_chart(fig2, width="stretch")
    st.caption("The cells were discharged to different cutoff voltages, so each is measured "
               "against its own starting capacity.")

with tab_proof:
    st.write("Synthetic single-cycle capacity dips were injected into the real cell data "
             "(30 trials per cell and size). The table shows how often each was detected.")
    proof = pd.DataFrame({
        "SOH drop": ["1%", "2%", "3%", "5%"],
        "B0005": ["0%", "40%", "87%", "100%"],
        "B0006": ["7%", "13%", "67%", "90%"],
        "B0007": ["20%", "70%", "97%", "100%"],
    })
    st.dataframe(proof, hide_index=True)
    st.caption("Detection is reliable from about a 3 to 5% single-cycle drop. "
               "Extra false flags were about 0.1 to 0.4 per run.")