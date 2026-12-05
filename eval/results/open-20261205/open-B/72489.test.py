import numpy as np
import pandas as pd
import pandas._testing as tm


def test_clip_0d_ndarray_bound():
    df = pd.DataFrame([[10, 20], [30, 40]])
    result = df.clip(np.array(15))
    expected = pd.DataFrame([[15, 20], [30, 40]])
    tm.assert_frame_equal(result, expected)
