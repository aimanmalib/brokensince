import pandas as pd
import pandas._testing as tm


def test_to_timedelta_list_float_unit():
    result = pd.to_timedelta([1.0, 1.01], unit="s")
    expected = pd.TimedeltaIndex(["0 days 00:00:01", "0 days 00:00:01.010000"]).astype("timedelta64[ns]")
    tm.assert_index_equal(result, expected)
