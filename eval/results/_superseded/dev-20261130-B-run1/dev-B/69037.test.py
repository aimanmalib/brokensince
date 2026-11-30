import numpy as np
import pandas as pd


def test_rolling_skew_after_all_nan_window():
    s = pd.Series([5, np.nan, np.nan, 2, 4, 6])
    result = s.rolling(3).skew()
    assert result.iloc[-1] == 0.0


def test_rolling_kurt_after_all_nan_window():
    k = pd.Series([5, np.nan, np.nan, np.nan, 2, 4, 6, 9])
    result = k.rolling(4).kurt()
    assert abs(result.iloc[-1] - (-0.416106)) < 1e-5
