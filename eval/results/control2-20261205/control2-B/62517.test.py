import numpy as np
import pandas as pd


def test_add_series_axis0_wide():
    N = 1500
    M = 1000
    df = pd.DataFrame(np.ones((N, M)))
    s = pd.Series(np.linspace(1, N, N))
    res = df.add(s, axis=0)
    expected = np.broadcast_to(np.arange(2, N + 2, dtype=float)[:, None], (N, M))
    np.testing.assert_array_equal(res.to_numpy(), expected)
