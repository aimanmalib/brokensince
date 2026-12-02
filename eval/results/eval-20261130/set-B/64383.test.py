import pandas as pd
import pandas._testing as tm


def test_sort_index_level_rangeindex_single_level():
    df = pd.DataFrame({"a": [1, 2, 3], "foo": [0, 1, 2]}).set_index(["foo"], drop=True)
    result = df.sort_index(level="foo")
    tm.assert_frame_equal(result, df)
