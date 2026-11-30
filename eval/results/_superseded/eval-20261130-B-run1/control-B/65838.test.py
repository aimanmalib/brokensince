import pandas as pd
import pandas._testing as tm


def test_dataframe_from_index_does_not_mutate_index():
    idx = pd.Index([1, 2, 3, 4], dtype="Int64")
    expected = idx.copy()
    df = pd.DataFrame(idx)
    df.iloc[0, 0] = 100
    tm.assert_index_equal(idx, expected)
