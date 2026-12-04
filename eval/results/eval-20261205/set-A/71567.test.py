import pandas as pd

def test_map_then_setitem():
    dtindex = pd.date_range("2026-10-24 23:56", "2026-10-25 00:56", freq="10min")
    s = pd.Series(dtindex)
    s = s.map(lambda dt: dt.replace(year=2067))
    s.iloc[-1] = s.iloc[-1]
