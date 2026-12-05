import pandas as pd
import pytest

pytest.importorskip("numba")


def test_rolling_var_numba_level_shift():
    x = [3, -1, 3, -1, 3,
         4294967299, 4294967295, 4294967299, 4294967295, 4294967299,
         4294967299, 4294967295, 4294967299, 4294967295, 4294967299]
    r = pd.Series(x, dtype="float64").rolling(5)
    result = r.var(ddof=0, engine="numba").iloc[-1]
    assert result == pytest.approx(3.84, rel=1e-6)
