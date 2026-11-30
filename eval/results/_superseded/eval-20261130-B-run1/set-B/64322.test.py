import pandas as pd
import pandas._testing as tm


def test_interpolate_both_limit_larger_than_len():
    ser = pd.Series([float("nan"), 1, 1, 1, 1, float("nan")])
    result = ser.interpolate(limit_direction="both", limit=10)
    expected = pd.Series([1.0, 1.0, 1.0, 1.0, 1.0, 1.0])
    tm.assert_series_equal(result, expected)
