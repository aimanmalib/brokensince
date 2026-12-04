import pandas as pd
from pandas.tseries.frequencies import to_offset


def test_to_timedelta_day_offset():
    result = pd.to_timedelta(to_offset('D'))
    assert result == pd.Timedelta(days=1)
