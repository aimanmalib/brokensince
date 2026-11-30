import pandas as pd


def test_to_numeric_leading_zeros_float_precision():
    s = pd.Series([0, 10084566.0, "10084566", "000000000010084566"])
    result = pd.to_numeric(s)
    assert result.tolist() == [0.0, 10084566.0, 10084566.0, 10084566.0]
