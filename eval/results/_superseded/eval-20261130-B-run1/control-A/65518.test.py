import numpy as np
import pandas as pd
import pandas._testing as tm


def test_masked_array_to_pd_array():
    a = np.ma.array([1, 2, 3, 4], mask=[False, True, False, True])
    result = pd.array(a)
    expected = pd.array([1, None, 3, None], dtype="Int64")
    tm.assert_extension_array_equal(result, expected)
