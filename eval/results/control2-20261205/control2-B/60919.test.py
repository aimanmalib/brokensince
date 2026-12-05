import pandas as pd
import pandas._testing as tm


def test_merge_asof_preserves_index():
    left = pd.DataFrame({"left_date": pd.date_range("2025-01-01", "2025-01-05")})
    left = left.drop([0, 1])
    right = pd.DataFrame(
        {"right_date": pd.date_range("2025-01-01", "2025-01-05"), "value": range(5)}
    )
    merged = pd.merge_asof(left, right, left_on="left_date", right_on="right_date")
    tm.assert_index_equal(merged.index, left.index)
