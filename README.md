# CellSense

An AI agent that investigates battery health from NASA aging data: it estimates state of health, flags abnormal capacity fade and explains likely causes, for drone and mobile robot batteries.

Built for Agent Stack 48 (Track 01: Specialized AI Agents).

## Data

We use the NASA Ames Prognostics Center of Excellence Li-ion Battery Aging Dataset (Saha and Goebel), cells B0005, B0006 and B0007. We obtained the files through the MathWorks copy of the dataset. The data is not stored in this repo, so please download it yourself:

https://ssd.mathworks.com/supportfiles/predmaint/batteryagingdata/nasa/BatteryAgingData.zip

Extract the `.mat` files into a folder named `data/`.

## Limitations

- The cells were tested with different discharge cutoff voltages (2.7 V for B0005, 2.5 V for B0006 and 2.2 V for B0007), so each cell's health is measured against its own starting capacity.
- Some cycles in the dataset are incomplete or are repeated charging without a discharge, and our loader handles them separately.
- This data comes from lab cells, not real drone or robot packs. This is a decision-support prototype and not a certified battery management system.
