import pandas as pd
from pandas.tseries.frequencies import to_offset


def test_to_timedelta_offsets_consistent():
    assert pd.to_timedelta(to_offset("h")) == pd.Timedelta(hours=1)
    assert pd.to_timedelta(to_offset("D")) == pd.Timedelta(days=1)
