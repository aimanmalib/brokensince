import numpy as np
import pandas as pd
import pandas._testing as tm


def test_skew_after_nobs_zero():
    s = pd.Series([5, np.nan, np.nan, 2, 4, 6])
    result = s.rolling(3).skew()
    assert result.iloc[-1] == 0.0


def test_kurt_after_nobs_zero():
    k = pd.Series([5, np.nan, np.nan, np.nan, 2, 4, 6, 9])
    result = k.rolling(4).kurt()
    np.testing.assert_allclose(result.iloc[-1], -0.416106, atol=1e-6)
