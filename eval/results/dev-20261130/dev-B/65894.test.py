import pandas as pd
import pandas._testing as tm


def test_isocalendar_pyarrow_date_keeps_index():
    ser = pd.Series(
        ["2026-01-01", "2026-06-17", "2026-12-31"],
        dtype="date32[day][pyarrow]",
        index=["a", "b", "c"],
    )
    result = ser.dt.isocalendar()
    tm.assert_index_equal(result.index, pd.Index(["a", "b", "c"]))
