import pandas as pd
import pandas.testing


def test_resample_D_vs_24h_closed_right():
    index = pd.date_range("1-1-2000", "2-15-2000", freq="h").union(
        pd.date_range("4-15-2000", "5-15-2000", freq="h")
    )
    s = pd.Series(range(len(index)), index=index)
    left = s.resample("D", label="right", closed="right").count()
    right = s.resample("24h", label="right", closed="right").count()
    pandas.testing.assert_series_equal(left, right, check_freq=False)
