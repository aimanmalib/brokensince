import pandas as pd
import pandas._testing as tm

def test_index_not_mutated():
    idx = pd.Index([1, 2, 3])
    df = pd.DataFrame(idx)
    df.iloc[0] = 99
    tm.assert_index_equal(idx, pd.Index([1, 2, 3]))
