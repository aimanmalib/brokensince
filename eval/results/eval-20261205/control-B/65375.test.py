import pandas as pd
import pandas._testing as tm


def test_index_and_is_intersection():
    indA = pd.Index([1, 3, 5, 7, 9])
    indB = pd.Index([2, 3, 5, 7, 11])
    result = indA & indB
    expected = pd.Index([3, 5, 7], dtype="int64")
    tm.assert_index_equal(result, expected)
