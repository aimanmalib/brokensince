import pandas as pd

def test_leading_zeros_float_mix():
    s = pd.Series([0, 10084566.0, "10084566", "000000000010084566"])
    result = pd.to_numeric(s)
    assert (result.iloc[1:] == 10084566).all()

def test_leading_zeros_coerce():
    s = pd.Series(["TWZ10084566", 10084566, "10084566", "000000000010084566"])
    result = pd.to_numeric(s, errors="coerce")
    assert (result.iloc[1:] == 10084566).all()
