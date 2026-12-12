"""Save each cell's discharge table as a small CSV so the deployed app does not
need the large raw .mat files. Run once: python -m src.export_processed"""
from src.loader import DATA_DIR, PROCESSED_DIR, _table_from_mat

PROCESSED_DIR.mkdir(exist_ok=True)
for cell in ["B0005", "B0006", "B0007"]:
    df = _table_from_mat(cell, DATA_DIR)
    df.to_csv(PROCESSED_DIR / f"{cell}_discharge.csv", index=False)
    print(f"{cell}: wrote {len(df)} rows")