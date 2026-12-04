import pandas as pd

def test_leading_zeros_float():
    s = pd.Series([0, 10084566.0, "10084566", "000000000010084566"])
    res = pd.to_numeric(s)
    assert res.iloc[3] == 10084566
    assert res.iloc[2] == 10084566
