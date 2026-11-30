import numpy as np
import pandas as pd


class OtherArray(np.ndarray):
    pass


def test_check_series_type_false_ndarray_subclass():
    arr = np.array([1])
    left = pd.Series(arr)
    right = pd.Series(arr.view(OtherArray))
    assert left.equals(right)
    pd.testing.assert_series_equal(left, right, check_series_type=False)
