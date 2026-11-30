import numpy as np
import pandas as pd


def test_combine_first_duplicate_index_identical():
    s1 = pd.Series([1.0, np.nan, 3.0], index=[0, 0, 1])
    s2 = pd.Series([10.0, 20.0, 30.0], index=[0, 0, 1])
    result = s1.combine_first(s2)
    expected = pd.Series([1.0, 20.0, 3.0], index=[0, 0, 1])
    pd.testing.assert_series_equal(result, expected)
