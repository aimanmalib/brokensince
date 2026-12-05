import pandas as pd

def test_td_nat():
    s = pd.Series([pd.Timedelta("NaT")])
    assert s.dtype == "timedelta64[ns]"
