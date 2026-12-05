import numpy as np
import pandas as pd


def test_rolling_mean():
    values = [-3.333333e-01, 0., 1.000000e+15, -4.874588e+14, 6.103516e-05, 0., 1.100000e+00, 0., 0.,
              -8.581237e+14, 0., 1.000000e+15, 0., 0., 0., 0., 0., -5.96e-03, 0., 0.]
    s = pd.Series(values, dtype=np.float64)
    window = 8
    ground_truth = np.sum(values[-window:]) / window
    r = s.rolling(window=window).mean()
    assert np.allclose(r.iloc[-1], ground_truth, rtol=0, atol=1e-2)
