import pandas as pd
import pandas._testing as tm

def test_interp():
    ser = pd.Series([float("nan"), 1, 1, 1, 1, float("nan")])
    result = ser.interpolate(limit_direction="both", limit=10)
    tm.assert_series_equal(result, pd.Series([1.0]*6))
