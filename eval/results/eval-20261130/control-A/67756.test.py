import pandas as pd

def test_value_counts_dtype():
    assert pd.Series(["a", "b"]).value_counts(normalize=False).dtype.kind == "u"
