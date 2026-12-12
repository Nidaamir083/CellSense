import json

from src.tools import compare_cells, find_anomalies, get_soh_summary

print(json.dumps(get_soh_summary("B0005"), indent=2))
print(json.dumps(find_anomalies("B0005"), indent=2))
print(json.dumps(compare_cells()["cycles_flagged_in_more_than_one_cell"]))