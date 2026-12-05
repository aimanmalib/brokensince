import pandas as pd


def test_rolling_last():
    s = pd.Series(range(5))
    s.rolling(3).last()
