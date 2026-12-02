import datetime
import pandas as pd
import pandas._testing as tm


def test_ts_eq_date():
    ts = pd.Series(
        [pd.Timestamp("2024-01-01"), None, pd.Timestamp("2024-06-15")],
        dtype="timestamp[ns][pyarrow]",
    )
    result = ts == datetime.date(2024, 1, 1)
    expected = pd.Series([True, None, False], dtype="bool[pyarrow]")
    tm.assert_series_equal(result, expected)
