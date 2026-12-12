import pandas as pd

from src.health import add_soh, end_of_life_cycle


def test_soh_matches_hand_calculation():
    df = pd.DataFrame({"discharge_no": [1, 2, 3, 4],
                       "capacity_ah": [2.0, 1.8, 1.6, 1.38]})
    out = add_soh(df)
    assert list(out["soh"].round(2)) == [1.0, 0.9, 0.8, 0.69]


def test_end_of_life_is_first_cycle_at_or_below_70_percent():
    df = pd.DataFrame({"discharge_no": [1, 2, 3, 4],
                       "capacity_ah": [2.0, 1.8, 1.6, 1.38]})
    assert end_of_life_cycle(add_soh(df)) == 4