import pandas as pd
import pandas._testing as tm


def test_dataframe_from_index_does_not_mutate_index():
    idx = pd.Index([1, 2, 3])
    df = pd.DataFrame(idx)
    df.iloc[0] = 99
    tm.assert_index_equal(idx, pd.Index([1, 2, 3]))
