# CellSense: Battery Health Investigation Agent

An AI agent that investigates battery health for drone and mobile-robot packs. It estimates state of health (SOH), flags unusual cycles in NASA battery aging data, and explains likely causes as hypotheses for an engineer to review.

**Live demo:** https://cellsense-xh4i8asvlgjaxdfvytryga.streamlit.app/
**Built for:** Agent Stack 48, Track 01 (Specialized AI Agents). Human+Tech Week area: Human+AI Collaboration and Trust.

## The problem

Drones and mobile robots depend on battery packs that degrade unpredictably. Engineers often read capacity and voltage logs by hand to decide whether a pack is ageing normally, and unusual cycles are easy to misread.

## What it does

- Computes state of health for each discharge cycle and the first cycle at or below the 70% end-of-life threshold.
- Flags cycles whose capacity, voltage or temperature jumps away from neighbouring cycles, and says whether capacity went up (recovery) or down (loss).
- Compares cells and finds flagged cycles shared across cells, which suggest experiment-level events instead of a fault in one cell.
- An AI agent (Gemini) calls these tools and writes a short investigation report with evidence, hypotheses and items for engineer review.
- The engineer records a decision (keep in service, schedule inspection, take out of service for review) in a downloadable log.

## How it works

```mermaid
flowchart LR
  A["NASA battery data (.mat or processed CSV)"] --> B["Loader"]
  B --> C["SOH and anomaly detection (tested Python)"]
  C --> D["Agent tools: get_soh_summary, find_anomalies, compare_cells"]
  D <--> E["Gemini agent"]
  E --> F["Investigation report (Streamlit)"]
  F --> G["Engineer decision log"]
```

**Nothing is taken on the AI's word.** All numbers come from tested code. The agent can only call the tools, must quote what they return, must describe causes as hypotheses and must say what was not checked (for example impedance). If the AI service is busy, the app retries and then falls back to a report computed directly from the tools. The agent only recommends, and a person decides.

## Results

| Cell | Discharge cycles | Start capacity | Final SOH | First cycle at or below 70% | Flagged cycles |
|---|---|---|---|---|---|
| B0005 | 163 | 1.856 Ah | 70.5% | 158 | 4 |
| B0006 | 163 | 2.035 Ah | 57.7% | 98 | 10 |
| B0007 | 163 | 1.891 Ah | 75.2% | never | 5 |

On B0005 and B0007 every flagged capacity event was an upward jump (a recovery). Cycles 29, 46 and 47 are flagged in all three cells and cycle 147 in two, which points to experiment-level events. We do not know the cause, and the agent presents it as a hypothesis.

**Fault-injection test.** We injected a single-cycle capacity dip of a known size into the real cell data at random positions (30 trials per cell and size) and measured how often the detector found it.

| SOH drop | B0005 | B0006 | B0007 |
|---|---|---|---|
| 1% | 0% | 7% | 20% |
| 2% | 40% | 13% | 70% |
| 3% | 87% | 67% | 97% |
| 5% | 100% | 90% | 100% |

Extra false flags were about 0.1 to 0.4 per run. These faults are synthetic.

## Limitations

- Only three NASA lab cells were used (B0005, B0006, B0007), not real drone or robot packs. This is a decision-support prototype, not a certified battery management system.
- The detector finds isolated single-cycle jumps. It can miss multi-cycle bumps and is weak below about a 2% drop.
- The cells were discharged to different cutoff voltages (reported as 2.7 V, 2.5 V and 2.2 V for B0005, B0006 and B0007), so each cell's SOH is measured against its own starting capacity.
- The 70% end-of-life threshold is a convention. B0005 reached it at cycle 158 and then recovered slightly to 70.5%.
- Impedance data was not used.
- The AI explanation is not deterministic and can differ between runs.

## Path to real-world adoption

1. Replace the loader with a reader for a robotics team's own cycle logs (capacity, voltage, temperature per discharge).
2. Calibrate the jump thresholds on that team's packs and known faults.
3. Connect the decision log to the team's existing maintenance workflow.

## Run it yourself

```bash
git clone https://github.com/Nidaamir083/CellSense.git
cd CellSense
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file containing `GEMINI_API_KEY=your_key`. Then:

```bash
python -m pytest
streamlit run app/streamlit_app.py
```

The repo includes small processed CSVs in `processed/`, so the app runs without the raw data. To use the raw files, download the NASA data (see below) and place the `.mat` files in `data/`.

## Repository layout

- `src/loader.py`: reads the NASA files into per-cycle tables
- `src/health.py`: state of health and end-of-life cycle
- `src/anomaly.py`: anomaly detection
- `src/tools.py`: tools the agent calls
- `src/agent.py`: Gemini agent with retries and offline fallback
- `src/evaluate_faults.py`: fault-injection test
- `app/streamlit_app.py`: the web app
- `tests/`: tests checked against hand calculations

## Data and credits

NASA Ames Prognostics Center of Excellence, Li-ion Battery Aging Datasets: B. Saha and K. Goebel (2007), "Battery Data Set", NASA Prognostics Data Repository. We obtained the files through a MathWorks copy:
https://ssd.mathworks.com/supportfiles/predmaint/batteryagingdata/nasa/BatteryAgingData.zip

The CSVs in `processed/` are derived from this data.

## Team

Nida Amir, Muhammad Daniyal Chishty, Muhammad Bilal Chishty