import pandas as pd
import pytest


def test_tz_localize_nonexistent_timedelta_overflow():
    dti = pd.DatetimeIndex(["2011-03-13 02:30"]).as_unit("ns")
    with_delta = pd.Timedelta(days=100_000)
    try:
        result = dti.tz_localize("US/Eastern", nonexistent=with_delta)
    except (OverflowError, pd.errors.OutOfBoundsDatetime, pd.errors.OutOfBoundsTimedelta):
        return
    # if no error, the result must be in the future (not wrapped)
    assert result[0].year > 2011
