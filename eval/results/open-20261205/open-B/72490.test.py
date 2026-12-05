import numpy as np
import pandas as pd


def test_timedelta_range_periods_exact_endpoints_ns():
    start = pd.Timedelta(days=1000) + pd.Timedelta(1, "ns")
    end = start + pd.Timedelta(14, "ns")
    tdi = pd.timedelta_range(start, end, periods=3, unit="ns")
    result = tdi.asi8 - start.value
    np.testing.assert_array_equal(result, np.array([0, 7, 14], dtype="int64"))
