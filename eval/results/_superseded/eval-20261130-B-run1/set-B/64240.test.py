import pandas as pd
from pandas.tseries.frequencies import to_offset


def test_to_timedelta_day_offset():
    pd.to_timedelta(to_offset("D"))
