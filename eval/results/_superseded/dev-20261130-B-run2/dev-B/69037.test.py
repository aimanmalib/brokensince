import numpy as np
import pandas as pd
import pandas._testing as tm


def test_skew_after_nobs_zero():
    s = pd.Series([5, np.nan, np.nan, 2, 4, 6])
    result = s.rolling(3).skew()
    expected = pd.Series([np.nan, np.nan, np.nan, np.nan, np.nan, 0.0])
    tm.assert_series_equal(result, expected)


def test_kurt_after_nobs_zero():
    k = pd.Series([5, np.nan, np.nan, np.nan, 2, 4, 6, 9])
    result = k.rolling(4).kurt()
    assert abs(result.iloc[-1] - (-0.416106)) < 1e-5
