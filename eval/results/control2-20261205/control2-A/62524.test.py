import pandas as pd
from datetime import timedelta

def test_it():
    assert isinstance(pd.Index([1]) * [timedelta(days=1)], pd.TimedeltaIndex)
    assert isinstance(pd.Index([1]) * [pd.Timedelta(1, "D")], pd.TimedeltaIndex)
