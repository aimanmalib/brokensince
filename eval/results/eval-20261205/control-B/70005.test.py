import pandas as pd
from pandas import Series


def test_unique_full_key_multiindex_dups_returns_series():
    columns = pd.MultiIndex.from_tuples(
        [("col1a", "col1b"), ("col2a", "col2b"), ("col2a", "col2b")]
    )
    df = pd.DataFrame([[10, 100, 70], [15, 120, 60]], columns=columns)
    r = df[("col1a", "col1b")]
    assert isinstance(r, Series)
