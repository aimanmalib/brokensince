import numpy as np
import pandas as pd


def test_json_normalize_top_level_nan():
    data = [
        {"id": 1, "name": "Cole Volk", "fitness": {"height": 130, "weight": 60}},
        np.nan,
        {"id": 2, "name": np.nan, "fitness": np.nan},
    ]
    pd.json_normalize(data)
