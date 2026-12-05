import pandas as pd

def test_nat_timedelta_series():
    s = pd.Series([pd.Timedelta("NaT")])
    assert s.dtype.kind == "m", s.dtype
