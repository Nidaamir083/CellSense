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

MINT, ORANGE, RED, BLUE = "#3DE0A0", "#F5A623", "#FF5A36", "#4FC3F7"
MUTED, PANEL = "#8DA2BB", "#10243A"
CELL_COLORS = {"B0005": MINT, "B0006": ORANGE, "B0007": BLUE}

st.set_page_config(page_title="CellSense", page_icon="🔋", layout="wide")

st.markdown(
    """
<style>
.hero {background: linear-gradient(135deg,#0F2A44 0%,#0A1628 55%,#12332F 100%);
       border:1px solid #1E3A56; border-radius:18px; padding:26px 32px; margin-bottom:18px;}
.hero .kicker {color:#8DA2BB; letter-spacing:.18em; font-size:.75rem; text-transform:uppercase;}
.hero .title {color:#FFFFFF; font-size:2.7rem; font-weight:800; line-height:1.15; margin-top:4px;}
.hero .title span {color:#3DE0A0;}
.hero .sub {color:#9FB3C8; font-size:1.05rem; margin-top:4px;}
.pill {display:inline-block; padding:4px 13px; border-radius:999px; border:1px solid #3DE0A0;
       color:#3DE0A0; font-size:.8rem; margin:12px 8px 0 0;}
.pill.o {border-color:#F5A623; color:#F5A623;}
.pill.b {border-color:#4FC3F7; color:#4FC3F7;}
.card {background:#10243A; border-radius:14px; padding:14px 18px; border-top:4px solid var(--c); min-height:140px;}
.card .label {color:#8DA2BB; font-size:.74rem; text-transform:uppercase; letter-spacing:.08em;}
.card .value {color:var(--c); font-size:1.7rem; font-weight:700; line-height:1.25; white-space:nowrap;}
.card .note {color:#8DA2BB; font-size:.78rem;}
.badge {display:inline-block; padding:5px 14px; border-radius:999px; font-weight:600;
        font-size:.85rem; background:var(--c); color:#0A1628;}
.disclaimer {color:#8DA2BB; font-size:.85rem; margin-top:6px;}
</style>
""",
    unsafe_allow_html=True,
)


def card(label, value, color, note=""):
    return (f'<div class="card" style="--c:{color}"><div class="label">{label}</div>'
            f'<div class="value">{value}</div><div class="note">{note}</div></div>')


def soh_band(soh):
    if soh >= 0.85:
        return "SOH above 85%", MINT
    if soh >= EOL_SOH:
        return "SOH between 70% and 85%", ORANGE
    return "SOH below 70%", RED


def style_fig(fig, height=430):
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(16,36,58,0.55)", height=height,
                      margin=dict(l=10, r=10, t=30, b=10),
                      legend=dict(orientation="h", y=-0.22))
    return fig


@st.cache_data
def load_cell(cell_id):
    return flag_anomalies(add_soh(discharge_table(cell_id)))


st.markdown(
    """
<div class="hero">
  <div class="kicker">Agent Stack 48 · Track 01 · Specialized AI Agent</div>
  <div class="title">Cell<span>Sense</span></div>
  <div class="sub">Battery health investigation agent for drone and mobile-robot packs</div>
  <span class="pill">State of health</span><span class="pill o">Anomaly flags</span>
  <span class="pill b">Agent report</span><span class="pill">Human decision</span>
  <div class="disclaimer">Decision-support prototype on NASA lab battery data.
  Not a certified battery management system.</div>
</div>
""",
    unsafe_allow_html=True,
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
final_soh = float(df["soh"].iloc[-1])
band_text, band_color = soh_band(final_soh)

k1, k2, k3, k4 = st.columns(4)
k1.markdown(card("Discharge cycles", len(df), BLUE, "in this cell's record"), unsafe_allow_html=True)
k2.markdown(card("Start capacity", f"{df['capacity_ah'].iloc[0]:.3f} Ah", MINT, "first discharge"),
            unsafe_allow_html=True)
k3.markdown(card("Final SOH", f"{final_soh:.1%}", band_color, band_text), unsafe_allow_html=True)
k4.markdown(card("First cycle at or below 70%", eol if eol is not None else "never",
                 ORANGE if eol is not None else MINT, "end-of-life threshold"),
            unsafe_allow_html=True)
st.write("")

tab_health, tab_agent, tab_compare, tab_proof = st.tabs(
    ["Health and anomalies", "Agent investigation", "Compare cells", "Validation"]
)

with tab_health:
    left, right = st.columns([2.2, 1])
    with right:
        gauge = go.Figure(go.Indicator(
            mode="gauge+number", value=final_soh * 100,
            number={"suffix": "%", "font": {"color": "#FFFFFF"}, "valueformat": ".1f"},
            title={"text": "State of health, last cycle", "font": {"color": MUTED, "size": 14}},
            gauge={"axis": {"range": [0, 100], "tickcolor": MUTED},
                   "bar": {"color": band_color}, "bgcolor": "#0A1628", "borderwidth": 0,
                   "steps": [{"range": [0, 70], "color": "#3A1F24"},
                             {"range": [70, 85], "color": "#3A3020"},
                             {"range": [85, 100], "color": "#113A33"}],
                   "threshold": {"line": {"color": ORANGE, "width": 4}, "thickness": 0.8,
                                 "value": 70}}))
        gauge.update_layout(height=300, paper_bgcolor="rgba(0,0,0,0)",
                            margin=dict(l=20, r=20, t=60, b=10))
        st.plotly_chart(gauge, width="stretch", theme=None)
        st.markdown(f'<span class="badge" style="--c:{band_color}">{band_text}</span>',
                    unsafe_allow_html=True)
    with left:
        fig = go.Figure()
        fig.add_scatter(x=df["discharge_no"], y=df["soh"], mode="lines", name="State of health",
                        line=dict(color=MINT, width=3))
        fig.add_hline(y=EOL_SOH, line_dash="dash", line_color=ORANGE,
                      annotation_text="70% threshold", annotation_font_color=ORANGE)
                flagged = df[df["anomaly"]]
        cap = flagged[flagged["flag_capacity"]]
        up = cap[cap["soh_jump"] > 0]
        down = cap[cap["soh_jump"] <= 0]
        other = flagged[~flagged["flag_capacity"]]
        fig.add_scatter(x=up["discharge_no"], y=up["soh"], mode="markers",
                        marker=dict(size=13, color=ORANGE, line=dict(width=2, color="#FFFFFF")),
                        name="flagged: capacity recovery")
        fig.add_scatter(x=down["discharge_no"], y=down["soh"], mode="markers",
                        marker=dict(size=13, color=RED, line=dict(width=2, color="#FFFFFF")),
                        name="flagged: capacity loss")
        fig.add_scatter(x=other["discharge_no"], y=other["soh"], mode="markers",
                        marker=dict(size=12, color=BLUE, symbol="diamond",
                                    line=dict(width=2, color="#FFFFFF")),
                        name="flagged: voltage or temperature only")
        fig.update_layout(xaxis_title="Discharge cycle", yaxis_title="SOH",
                          yaxis=dict(range=[0.5, 1.03]))
        st.plotly_chart(style_fig(fig), width="stretch", theme=None)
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
        fig2.add_scatter(x=d["discharge_no"], y=d["soh"], mode="lines", name=c,
                         line=dict(color=CELL_COLORS[c], width=3))
    fig2.add_hline(y=EOL_SOH, line_dash="dash", line_color=RED,
                   annotation_text="70% threshold", annotation_font_color=RED)
    fig2.update_layout(xaxis_title="Discharge cycle", yaxis_title="SOH",
                       yaxis=dict(range=[0.5, 1.03]))
    st.plotly_chart(style_fig(fig2, 460), width="stretch", theme=None)
    st.caption("The cells were discharged to different cutoff voltages, so each is measured "
               "against its own starting capacity.")

with tab_proof:
    st.write("Synthetic single-cycle capacity dips were injected into the real cell data "
             "(30 trials per cell and size). The chart shows how often each was detected.")
    sizes = ["1%", "2%", "3%", "5%"]
    rates = {"B0005": [0, 40, 87, 100], "B0006": [7, 13, 67, 90], "B0007": [20, 70, 97, 100]}
    fig3 = go.Figure()
    for c, vals in rates.items():
        fig3.add_bar(x=sizes, y=vals, name=c, marker_color=CELL_COLORS[c],
                     text=[f"{v}%" for v in vals], textposition="outside")
    fig3.update_layout(barmode="group", xaxis_title="Injected SOH drop",
                       yaxis_title="Detected (%)", yaxis=dict(range=[0, 115]))
    st.plotly_chart(style_fig(fig3, 420), width="stretch", theme=None)
    st.caption("Detection reaches 90 to 100% at a 5% drop, and 67 to 97% at 3%. "
               "Extra false flags were about 0.1 to 0.4 per run. These faults are synthetic.")