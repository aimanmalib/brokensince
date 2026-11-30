import pandas as pd
import pandas._testing as tm


def test_to_pydatetime_preserves_index():
    s = pd.Series(
        pd.to_datetime(["2026-01-01", "2026-02-01", "2026-03-01"]), index=[10, 11, 12]
    )
    result = s.dt.to_pydatetime()
    tm.assert_index_equal(result.index, s.index)
