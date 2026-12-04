import pandas as pd
import pandas._testing as tm


def test_iloc_negative_step_slice_setitem():
    s = pd.Series([2, 13, 7, 9, 3], index=["a", "b", "c", "d", "e"])
    s.iloc[::-2] = [11, 5, 15]
    expected = pd.Series([15, 13, 5, 9, 11], index=["a", "b", "c", "d", "e"])
    tm.assert_series_equal(s, expected)
