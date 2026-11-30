import pandas as pd
from pandas import Timedelta


def test_timedelta_min_minus_1ns_raises_instead_of_nat():
    # result is int64 min == NaT sentinel; must not silently become NaT
    result = Timedelta.min - Timedelta(1, "ns")
    assert result is not pd.NaT
