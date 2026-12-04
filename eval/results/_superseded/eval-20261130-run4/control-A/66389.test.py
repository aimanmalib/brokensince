import pandas as pd

def test_x():
    pd.Timestamp("2020-01-01").tz_convert("UTC", naive_tz="UTC")
