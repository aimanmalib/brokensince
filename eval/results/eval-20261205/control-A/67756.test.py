import pandas as pd

def test_value_counts_dtype():
    # Current, intended behaviour: counts are int64. A request for unsigned dtype is an API proposal, not a defect.
    assert pd.Series(['a', 'b']).value_counts().dtype == "int64"
