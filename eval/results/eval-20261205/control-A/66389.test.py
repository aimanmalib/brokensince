import pandas as pd

def test_tz_convert_naive_tz_kwarg():
    ts = pd.Timestamp("2024-01-01")
    ts.tz_convert("UTC", naive_tz="UTC")
