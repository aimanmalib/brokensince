import pandas as pd
import pandas._testing as tm


def test_to_timedelta_float_list_unit():
    result = pd.to_timedelta([1.0, 1.01], unit="s")
    expected = pd.TimedeltaIndex(["0 days 00:00:01", "0 days 00:00:01.010000"])
    tm.assert_index_equal(result, expected, exact=False)
    assert result[0] == pd.Timedelta(seconds=1)
