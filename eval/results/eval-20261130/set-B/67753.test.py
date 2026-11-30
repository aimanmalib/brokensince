import pandas as pd
import pyarrow as pa


def test_interval_tz_to_arrow():
    ser = pd.Series(
        pd.IntervalIndex.from_breaks(pd.date_range("2012", periods=5, tz="Europe/Brussels"))
    )
    pa.array(ser)
