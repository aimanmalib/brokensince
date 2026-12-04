import pandas as pd


def test_value_counts_unsigned():
    result = pd.Series(["a", "b"]).value_counts(normalize=False)
    assert result.dtype.kind == "u"
