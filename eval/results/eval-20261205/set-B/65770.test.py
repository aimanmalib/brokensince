import numpy as np
import pandas as pd


class OtherArray(np.ndarray):
    pass


def test_assert_series_equal_ndarray_subclass():
    arr = np.array([1])
    left = pd.Series(arr)
    right = pd.Series(arr.view(OtherArray))
    pd.testing.assert_series_equal(left, right, check_series_type=False)
