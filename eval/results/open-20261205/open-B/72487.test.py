import numpy as np
import pandas as pd
import pandas._testing as tm


def test_ufunc_kwargs():
    df = pd.DataFrame({"a": [1.0, 3.0, 5.0]})
    result = df.assign(c=np.add(pd.col("a"), 1, dtype="float32"))
    expected = df.assign(c=np.add(df["a"], 1, dtype="float32"))
    tm.assert_frame_equal(result, expected)
