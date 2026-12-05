import numpy as np
import pandas as pd
from numpy.testing import assert_array_equal


def test_add_series_axis0_wide():
    N = 1500
    M = 1000
    df = pd.DataFrame(np.ones((N, M)))
    s = pd.Series(np.linspace(1, N, N))
    res = df.add(s, axis=0)
    expected = np.arange(2, N + 2)
    for i in range(M):
        assert_array_equal(res.iloc[:, i], expected, err_msg=f"column {i} failed")
