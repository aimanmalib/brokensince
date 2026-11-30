import pandas as pd

def test_a():
    s = pd.Series([0, 10084566.0, "10084566", "000000000010084566"])
    r = pd.to_numeric(s)
    assert r.iloc[3] == 10084566.0
