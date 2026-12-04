import pandas as pd
import pandas._testing as tm


def test_insert_bool_into_float64_index_casts_to_object():
    idx = pd.Index(pd.array([1.0, 2.0, 3.0, 4.0]))
    result = idx.insert(1, False)
    expected = pd.Index([1.0, False, 2.0, 3.0, 4.0], dtype=object)
    tm.assert_index_equal(result, expected)
