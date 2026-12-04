import pandas as pd
from pandas.tseries.frequencies import to_offset


def _ok(freq):
    try:
        pd.to_timedelta(to_offset(freq))
        return True
    except ValueError:
        return False


def test_to_timedelta_offsets_consistent():
    assert _ok("D") == _ok("h")
