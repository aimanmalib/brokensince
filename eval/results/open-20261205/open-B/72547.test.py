import numpy as np
import pandas as pd


def test_interval_min_max_all_na():
    ser = pd.Series(pd.array([np.nan, np.nan], dtype="interval[float64, right]"))
    assert pd.isna(ser.min())
    assert pd.isna(ser.max())
