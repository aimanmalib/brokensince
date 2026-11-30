import pandas as pd
import pandas._testing as tm


def test_sort_values_ignore_index_already_sorted():
    x = pd.Series([1, 2, 3], index=[2, 3, 4])
    result = x.sort_values(ignore_index=True)
    expected = pd.Series([1, 2, 3], index=pd.RangeIndex(3))
    tm.assert_series_equal(result, expected)
