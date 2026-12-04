import numpy as np
import pandas as pd
import pandas._testing as tm


def test_series_unstack_nan_sort_false():
    ser = pd.Series(
        [1.0, 2.0, 3.0],
        index=pd.MultiIndex.from_tuples(
            [("r", 8.0), ("r", 7.0), ("r", np.nan)], names=["x", "z"]
        ),
    )
    result = ser.unstack(1, sort=False)
    expected = ser.to_frame("v").unstack(1, sort=False)
    expected.columns = expected.columns.droplevel(0)
    tm.assert_frame_equal(result, expected)
