import pandas as pd
from datetime import timedelta


def test_index_mul_list_timedelta():
    r1 = pd.Index([1]) * [timedelta(days=1)]
    r2 = pd.Index([1]) * [pd.Timedelta(1, "D")]
    assert isinstance(r1, pd.TimedeltaIndex)
    assert isinstance(r2, pd.TimedeltaIndex)
