import pandas as pd
from pandas.tseries.frequencies import to_offset


def test_day_offset():
    pd.to_timedelta(to_offset('D'))
