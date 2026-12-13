import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

from src import tools

load_dotenv()
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL")  # optional second model
RETRY_CODES = {429, 500, 502, 503, 504}

SYSTEM = """You are a battery health investigation assistant for engineers who
manage drone and mobile-robot battery packs. You have tools that compute
state of health (SOH) and flag unusual cycles from NASA lab battery data.

Rules:
- Always call the tools before answering. Never invent or estimate numbers.
- Quote the numbers the tools return, with the cycle numbers they refer to.
- Describe possible causes as hypotheses, never as established diagnoses.
- If flagged cycles appear in several cells, say this points to experiment-level
  events rather than a fault in one cell.
- A capacity jump upward is a recovery, not a loss. Say which one it is.
- This is lab data, not real drone packs. Do not claim a pack is safe or unsafe.
- Only make claims about a cell, cycle or measurement that appears in tool output. If something was not checked (for example impedance), say so.
- If a cell first reached the 70% threshold at some cycle but its final SOH is above it, say it first reached the threshold at that cycle and later recovered slightly to its final value. Do not claim it avoided the threshold.
- For voltage and temperature flags the tools do not give a direction. Say "voltage anomaly" or "temperature anomaly", never "drop", "spike" or "loss".
- Only call something a capacity loss or recovery when the capacity_direction field says so. If it says "not a capacity flag", do not describe it as a capacity change.
- Do not claim the cells were tested in parallel or at the same time. Say shared cycle numbers suggest a common event, and use which_cells_flagged_each_shared_cycle to say exactly which cells.
- End with a short 'Recommended for engineer review' list. You only recommend;
  a human engineer decides what to do.
Be concise: a short summary, then evidence, then hypotheses, then the review list."""

def _api_key():
    key = os.getenv("GEMINI_API_KEY")
    if key:
        return key
    try:
        import streamlit as st
        return st.secrets["GEMINI_API_KEY"]
    except Exception:
        raise RuntimeError("GEMINI_API_KEY is not set")


def _call_model(client, model, question):
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM,
        tools=[tools.get_soh_summary, tools.find_anomalies, tools.compare_cells],
        temperature=0.2,
    )
    response = client.models.generate_content(model=model, contents=question, config=config)
    used = []
    for turn in getattr(response, "automatic_function_calling_history", None) or []:
        for part in getattr(turn, "parts", None) or []:
            call = getattr(part, "function_call", None)
            if call:
                used.append(f"{call.name}({dict(call.args or {})})")
    return response.text, used


def offline_report(cell_id):
    """Plain report built only from the tools, used if the AI is unavailable."""
    s = tools.get_soh_summary(cell_id)
    a = tools.find_anomalies(cell_id)
    shared = tools.compare_cells()["cycles_flagged_in_more_than_one_cell"]
    eol = s["first_cycle_at_or_below_threshold"]
    lines = [
        f"AI explanation unavailable right now. Computed results for {cell_id}:",
        f"- Capacity fell from {s['start_capacity_ah']} Ah to {s['final_capacity_ah']} Ah "
        f"(final SOH {s['final_soh_percent']}%) over {s['discharge_cycles']} discharge cycles.",
        f"- First cycle at or below {s['end_of_life_threshold_percent']:.0f}% SOH: "
        f"{eol if eol is not None else 'never reached'}.",
        f"- {a['flagged_count']} cycle(s) flagged:",
    ]
    for e in a["events"]:
        lines.append(f"  - cycle {e['discharge_cycle']}: {', '.join(e['flag_types'])}, "
                     f"{e['capacity_direction']}, {e['soh_jump_percent_vs_neighbours']}% vs neighbours")
    shared_here = [e["discharge_cycle"] for e in a["events"] if e["discharge_cycle"] in shared]
    if shared_here:
        lines.append(f"- Cycles {shared_here} are also flagged in other cells, which suggests "
                     "experiment-level events rather than a fault in this cell.")
    lines.append("- For engineer review: the flagged cycles above. No action has been taken.")
    return "\n".join(lines)


def investigate(question, cell_id="B0005", attempts=4):
    """Ask the agent. Retries when the AI service is busy; if it stays
    unavailable, returns a report computed directly from the tools."""
    client = genai.Client(api_key=_api_key())
    models = [m for m in (MODEL, FALLBACK_MODEL) if m]
    for model in models:
        for attempt in range(attempts):
            try:
                return _call_model(client, model, question)
            except errors.APIError as exc:
                if getattr(exc, "code", None) not in RETRY_CODES:
                    raise
                time.sleep(2 ** attempt)  # wait 1s, 2s, 4s, 8s
    return offline_report(cell_id), ["fallback: AI service unavailable"]