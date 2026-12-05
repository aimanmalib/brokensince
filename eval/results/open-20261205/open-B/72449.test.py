import pandas as pd


def test_cut_datetime_short_range_keeps_min():
    s = pd.Series(pd.date_range("2026-01-01 10:00", periods=11, freq="min", unit="s"))
    result = pd.cut(s, 5)
    assert result.isna().sum() == 0
