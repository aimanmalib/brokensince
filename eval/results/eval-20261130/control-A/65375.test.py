import pandas as pd
import pandas._testing as tm

def test_index_and():
    a = pd.Index([1, 3, 5, 7, 9])
    b = pd.Index([2, 3, 5, 7, 11])
    tm.assert_index_equal(a & b, pd.Index([3, 5, 7], dtype="int64"))
