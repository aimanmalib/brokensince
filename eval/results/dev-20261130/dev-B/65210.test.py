import pandas as pd
import pandas._testing as tm


def test_take_fill_value_int_index():
    idx = pd.Index([1, 2, 3])
    result = idx.take([0, -1], allow_fill=True, fill_value=99)
    expected = pd.Index([1, 99])
    tm.assert_index_equal(result, expected)
