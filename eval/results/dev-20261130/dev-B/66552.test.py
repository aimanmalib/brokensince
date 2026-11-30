import pandas as pd
from pandas import Timedelta, Timestamp


def test_min_minus_1ns_not_nat():
    res = Timestamp.min - Timedelta(1, "ns")
    assert res is not pd.NaT
