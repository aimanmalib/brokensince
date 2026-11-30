import pandas as pd
import pandas._testing as tm


def test_to_timedelta_unit_m_mixed():
    result = pd.to_timedelta([0.5, 2], unit="m")
    expected = pd.TimedeltaIndex(["0 days 00:00:30", "0 days 00:02:00"])
    tm.assert_index_equal(result, expected, exact=False)
    assert (result.asi8 if result.dtype == "m8[ns]" else result.as_unit("ns").asi8).tolist() == [30_000_000_000, 120_000_000_000]
