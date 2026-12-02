import numpy as np
import pandas as pd
import pandas._testing as tm


def test_array_masked_preserves_missing():
    a = np.ma.array([1, 2, 3, 4], mask=[False, True, False, True])
    result = pd.array(a)
    expected = pd.array([1, pd.NA, 3, pd.NA], dtype="Int64")
    tm.assert_extension_array_equal(result, expected)
